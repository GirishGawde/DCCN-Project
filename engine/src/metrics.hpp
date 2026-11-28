#pragma once

#include <vector>
#include "json_io.hpp"

class MetricsCalculator {
public:
    static StrategyMetrics compute(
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
    );
};
