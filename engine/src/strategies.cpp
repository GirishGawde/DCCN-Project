#include "strategies.hpp"
#include "metrics.hpp"
#include "crc16.hpp"
#include <iostream>
#include <unordered_set>
#include <unordered_map>
#include <algorithm>

EngineOutput StrategyRunner::run(const EngineInput& input, bool verbose) {
    EngineOutput out;
    out.version = 1;
    out.engine = "bus_engine 1.0";

    for (const auto& bus : input.buses) {
        std::string busIdStr = std::to_string(bus.id);
        int totalSent = input.ticks - bus.startTick;
        if (totalSent < 0) totalSent = 0;

        // Base arrival events for attempt 0
        std::unordered_map<int, std::vector<TransmissionEvent>> arrivalQueue;
        for (int seq = 0; seq < totalSent; ++seq) {
            int sentTick = bus.startTick + seq;
            auto evs = LinkModel::transmit(input.seed, input.link, bus.id, seq, sentTick, 0, input.ticks);
            for (const auto& ev : evs) {
                arrivalQueue[ev.arrivalTick].push_back(ev);
            }
        }

        // =========================================================
        // 1. None Strategy (UDP-like)
        // Discards corrupted and duplicate. Accepts out-of-order.
        // =========================================================
        int noneShownSeq = -1;
        int noneLastArrivalTick = -1;
        std::vector<int> noneShown(input.ticks, -1);
        std::vector<double> noneAgeS(input.ticks, 0.0);
        std::unordered_set<int> noneAcceptedSeqs;
        int noneTransmissions = totalSent;

        // =========================================================
        // 2. Inorder Strategy (TCP-like)
        // Resend lost/corrupted packets after rto until delivered (cap 60)
        // =========================================================
        int inorderExpected = 0;
        int inorderShownSeq = -1;
        std::unordered_map<int, int> inorderBuffer;
        std::unordered_map<int, int> inorderNextRetry;
        std::unordered_map<int, int> inorderAttempts;
        std::vector<int> inorderShown(input.ticks, -1);
        std::vector<double> inorderAgeS(input.ticks, 0.0);
        int inorderTransmissions = totalSent;
        std::unordered_map<int, std::vector<TransmissionEvent>> inorderQueue = arrivalQueue;

        // =========================================================
        // 3. Selective Strategy (DCCN Proposed)
        // Verify CRC, drop duplicates, show newest accepted packet.
        // When newer packet arrives and older is missing: notice at arrival tick.
        // If (noticeTick - seq) <= maxAge: request one resend sent at noticeTick + delayTicks.
        // =========================================================
        int selShownSeq = -1;
        int selHighestAccepted = -1;
        std::unordered_set<int> selAcceptedSeqs;
        std::unordered_map<int, int> selAttempts;
        std::vector<int> selShown(input.ticks, -1);
        std::vector<double> selAgeS(input.ticks, 0.0);
        int selTransmissions = totalSent;
        std::unordered_map<int, std::vector<TransmissionEvent>> selQueue = arrivalQueue;

        std::map<int, PacketRecord> packetRecords;
        for (int seq = 0; seq < totalSent; ++seq) {
            PacketRecord rec;
            rec.seq = seq;
            rec.sentTick = bus.startTick + seq;
            rec.arrivalTick = -1;
            rec.status = "lost";
            packetRecords[seq] = rec;
        }

        int rto = 2 * input.link.delayTicks + 2;

        // --- Tick-by-tick simulation loop ---
        for (int t = 0; t < input.ticks; ++t) {
            // -----------------------------------------------------
            // Tick: None
            // -----------------------------------------------------
            if (arrivalQueue.count(t)) {
                for (const auto& ev : arrivalQueue[t]) {
                    if (!Packet::verifyChecksum(ev.rawBytes) || ev.isDuplicate) {
                        continue;
                    }
                    noneAcceptedSeqs.insert(ev.seq);
                    if (ev.arrivalTick > noneLastArrivalTick) {
                        noneShownSeq = ev.seq;
                        noneLastArrivalTick = ev.arrivalTick;
                    }
                }
            }
            noneShown[t] = noneShownSeq;
            // Age = time since the SENT tick of the shown packet, not since its seq number.
            // sentTick = startTick + seq, so ageS = (t - (startTick + seq)) * tickSeconds.
            // When startTick==0 this equals (t - seq)*tickSeconds; for staggered buses the
            // seq-only formula produced falsely large ages (bug: Bus 2 startTick=40 showed 210s).
            noneAgeS[t] = (noneShownSeq < 0) ? (t + 1) * input.tickSeconds
                                             : (t - (bus.startTick + noneShownSeq)) * input.tickSeconds;

            // -----------------------------------------------------
            // Tick: Inorder
            // -----------------------------------------------------
            if (inorderQueue.count(t)) {
                for (const auto& ev : inorderQueue[t]) {
                    if (!Packet::verifyChecksum(ev.rawBytes)) {
                        continue;
                    }
                    if (!inorderBuffer.count(ev.seq)) {
                        inorderBuffer[ev.seq] = ev.arrivalTick;
                    }
                }
            }
            while (inorderBuffer.count(inorderExpected)) {
                inorderShownSeq = inorderExpected;
                inorderExpected++;
            }
            inorderShown[t] = inorderShownSeq;
            inorderAgeS[t] = (inorderShownSeq < 0) ? (t + 1) * input.tickSeconds
                                                   : (t - (bus.startTick + inorderShownSeq)) * input.tickSeconds;

            // Inorder retransmission: resend any lost or corrupted packets after rto ticks,
            // repeating until delivered (cap 60 attempts).
            // Any sequence number sent up to t that has not arrived yet gets resent.
            for (int missingSeq = 0; missingSeq < totalSent; ++missingSeq) {
                int sentTick = bus.startTick + missingSeq;
                if (sentTick > t) break; // Not sent yet
                if (inorderBuffer.count(missingSeq)) continue; // Already delivered

                if (!inorderNextRetry.count(missingSeq)) {
                    inorderNextRetry[missingSeq] = sentTick + rto;
                }
                if (t >= inorderNextRetry[missingSeq]) {
                    int attempt = inorderAttempts[missingSeq] + 1;
                    if (attempt <= 60) {
                        inorderAttempts[missingSeq] = attempt;
                        inorderTransmissions++;
                        inorderNextRetry[missingSeq] = t + rto;
                        auto resends = LinkModel::transmit(input.seed, input.link, bus.id, missingSeq, t, attempt, input.ticks);
                        for (const auto& ev : resends) {
                            inorderQueue[ev.arrivalTick].push_back(ev);
                        }
                    }
                }
            }

            // -----------------------------------------------------
            // Tick: Selective
            // -----------------------------------------------------
            std::vector<int> newlyAccepted;
            if (selQueue.count(t)) {
                for (const auto& ev : selQueue[t]) {
                    int seq = ev.seq;
                    if (seq >= totalSent) continue;

                    if (ev.isDuplicate) {
                        if (selAcceptedSeqs.count(seq)) {
                            packetRecords[seq].status = "duplicate";
                        }
                        continue;
                    }

                    if (!Packet::verifyChecksum(ev.rawBytes) || ev.corrupted) {
                        packetRecords[seq].status = "corrupted";
                        packetRecords[seq].arrivalTick = ev.arrivalTick;
                        continue;
                    }

                    if (selAcceptedSeqs.count(seq)) {
                        packetRecords[seq].status = "duplicate";
                        continue;
                    }

                    // Packet accepted intact
                    selAcceptedSeqs.insert(seq);
                    packetRecords[seq].arrivalTick = ev.arrivalTick;
                    if (selAttempts[seq] > 0) {
                        packetRecords[seq].status = "recovered";
                    } else {
                        packetRecords[seq].status = "accepted";
                    }

                    if (seq > selHighestAccepted) {
                        selHighestAccepted = seq;
                    }
                    if (selShownSeq < 0 || seq > selShownSeq) {
                        selShownSeq = seq;
                    }
                    newlyAccepted.push_back(seq);
                }
            }
            selShown[t] = selShownSeq;
            selAgeS[t] = (selShownSeq < 0) ? (t + 1) * input.tickSeconds
                                           : (t - (bus.startTick + selShownSeq)) * input.tickSeconds;

            // When a newer packet arrives and an older one is missing,
            // receiver notices at the arrival tick of the earliest newer packet.
            // If (noticeTick - seq) <= maxAge: request one resend (sent at noticeTick + delayTicks).
            for (int newSeq : newlyAccepted) {
                for (int oldSeq = 0; oldSeq < newSeq; ++oldSeq) {
                    if (selAcceptedSeqs.count(oldSeq)) continue;
                    if (selAttempts.count(oldSeq)) continue; // already requested

                    // Age of this gap = current tick - sent tick of the missing packet.
                    // sentTick = startTick + oldSeq; use sent tick, not raw seq.
                    int ageAtNotice = t - (bus.startTick + oldSeq);
                    if (ageAtNotice <= input.maxAge) {
                        // Request 1 resend attempt
                        selAttempts[oldSeq] = 1;
                        selTransmissions++;
                        int resendSendTick = t + input.link.delayTicks;
                        if (resendSendTick < input.ticks) {
                            auto resends = LinkModel::transmit(input.seed, input.link, bus.id, oldSeq, resendSendTick, 1, input.ticks);
                            for (const auto& ev : resends) {
                                selQueue[ev.arrivalTick].push_back(ev);
                            }
                        }
                    } else {
                        if (packetRecords[oldSeq].status == "lost") {
                            packetRecords[oldSeq].status = "skipped";
                        }
                    }
                }
            }

            // Check if any missing sequences are now too old
            for (int seq = 0; seq <= selHighestAccepted; ++seq) {
                if (!selAcceptedSeqs.count(seq)) {
                    if ((t - (bus.startTick + seq)) > input.maxAge && packetRecords[seq].status == "lost") {
                        packetRecords[seq].status = "skipped";
                    }
                }
            }
        } // end ticks loop

        // Compute metrics
        auto noneMetrics = MetricsCalculator::compute(
            noneShown, noneAgeS, input.ticks, input.tickSeconds, input.routeKm,
            input.link.delayTicks, noneTransmissions, totalSent, static_cast<int>(noneAcceptedSeqs.size()), false
        );
        auto inorderMetrics = MetricsCalculator::compute(
            inorderShown, inorderAgeS, input.ticks, input.tickSeconds, input.routeKm,
            input.link.delayTicks, inorderTransmissions, totalSent, totalSent, true
        );
        auto selMetrics = MetricsCalculator::compute(
            selShown, selAgeS, input.ticks, input.tickSeconds, input.routeKm,
            input.link.delayTicks, selTransmissions, totalSent, static_cast<int>(selAcceptedSeqs.size()), false
        );

        out.results[busIdStr]["none"] = StrategyResult{noneShown, noneAgeS, noneMetrics};
        out.results[busIdStr]["inorder"] = StrategyResult{inorderShown, inorderAgeS, inorderMetrics};
        out.results[busIdStr]["selective"] = StrategyResult{selShown, selAgeS, selMetrics};

        for (const auto& pair : packetRecords) {
            out.packets[busIdStr].push_back(pair.second);
        }

        if (verbose && bus.id == input.buses[0].id) {
            std::cerr << "--- [VERBOSE] Packet Fates for Bus " << bus.id << " ---" << std::endl;
            for (const auto& pktRec : out.packets[busIdStr]) {
                std::cerr << "Seq " << pktRec.seq
                          << " | SentTick " << pktRec.sentTick
                          << " | ArrivalTick " << (pktRec.arrivalTick >= 0 ? std::to_string(pktRec.arrivalTick) : "None")
                          << " | Status: " << pktRec.status << std::endl;
            }
            std::cerr << "-----------------------------------------------" << std::endl;
        }
    }

    return out;
}
