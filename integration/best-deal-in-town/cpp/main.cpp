#include <cstdlib>
#include <iostream>
#include <string>

#include <cpr/cpr.h>
#include <nlohmann/json.hpp>

const std::string BASE_URL =
    "https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/";

int main() {
    const char* token_value = std::getenv("BEST_DEAL_TOKEN");
    const std::string token = token_value ? token_value : "";

    // This local example checks that your starter runs. No API request is made.
    const auto example = nlohmann::json::parse(
        R"({"message": "Best Deal in Town starter is ready."})"
    );
    std::cout << example.at("message").get<std::string>() << '\n';

    // Begin your solution here when your interviewer provides the task.
    return 0;
}
