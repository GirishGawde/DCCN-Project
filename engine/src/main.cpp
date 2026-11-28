#include <iostream>
#include <string>
#include <sstream>
#include "json_io.hpp"
#include "strategies.hpp"

int main(int argc, char* argv[]) {
    bool verbose = false;

    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--verbose") {
            verbose = true;
        } else if (arg == "--help" || arg == "-h") {
            std::cout << "Usage: bus_engine [--verbose] < input.json > output.json" << std::endl;
            return 0;
        }
    }

    // Read full JSON string from standard input
    std::string inputStr;
    {
        std::ostringstream ss;
        ss << std::cin.rdbuf();
        inputStr = ss.str();
    }

    if (inputStr.empty()) {
        std::cerr << "Error: Empty input received on stdin." << std::endl;
        return 2;
    }

    EngineInput input;
    std::string errorMsg;
    if (!JsonIO::parseInput(inputStr, input, errorMsg)) {
        std::cerr << "Input validation error: " << errorMsg << std::endl;
        return 2; // Exit code 2 for invalid input
    }

    try {
        EngineOutput output = StrategyRunner::run(input, verbose);
        std::string outputJson = JsonIO::serializeOutput(output);
        std::cout << outputJson << std::endl;
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "Internal simulation error: " << ex.what() << std::endl;
        return 1;
    } catch (...) {
        std::cerr << "Unknown internal simulation error occurred." << std::endl;
        return 1;
    }
}
