#pragma once

#include <vector>
#include <map>
#include <string>
#include "json_io.hpp"
#include "link.hpp"

// Runs the three strategies: None, Inorder, Selective for all buses.
class StrategyRunner {
public:
    static EngineOutput run(const EngineInput& input, bool verbose);
};
