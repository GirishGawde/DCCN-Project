#include "metrics.hpp"
#include <cmath>
#include <unordered_set>
#include <algorithm>

StrategyMetrics MetricsCalculator::compute(
    const std::vector<int>& shownSeq,
    const std::vector<double>& ageS,
    int ticks,
    int tickSeconds,
    double routeKm,
    int delayTicks,
    int totalTransmissions,
    int totalSent,
    int usablePackets,
    bool isInorder
) {
    StrategyMetrics m;
    if (ticks <= 0) return m;

    double sumAge = 0.0;
    double maxAge = 0.0;
    for (double a : ageS) {
        sumAge += a;
        if (a > maxAge) maxAge = a;
    }

    m.avgAgeS = std::round((sumAge / ticks) * 100.0) / 100.0;
    m.maxAgeS = std::round(maxAge * 100.0) / 100.0;

    // errorM = mean(age in ticks) * (1 / ticks) * routeKm * 1000
    double meanAgeTicks = (tickSeconds > 0) ? (m.avgAgeS / tickSeconds) : 0.0;
    m.errorM = std::round((meanAgeTicks * (1.0 / ticks) * routeKm * 1000.0) * 100.0) / 100.0;

    // deliveryPct = usable packets / ticks (or deliverable packets)
    // For inorder: 100 unless capped
    if (isInorder) {
        m.deliveryPct = 100;
    } else {
        int deliverable = std::max(1, totalSent - delayTicks);
        m.deliveryPct = std::min(100, static_cast<int>(std::round(100.0 * usablePackets / deliverable)));
    }

    // overhead: total transmissions / ticks
    m.overhead = std::round((static_cast<double>(totalTransmissions) / ticks) * 1000.0) / 1000.0;

    return m;
}
