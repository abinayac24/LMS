#include <iostream>
#include <string>

int main() {
    for (std::string email : {"maya@example.com", "invalid-address"}) {
        if (auto at = email.find('@'); at != std::string::npos) {
            std::cout << email.substr(0, at) << " at " << email.substr(at + 1) << '\n';
        } else {
            std::cout << email << " has no @ (find returned npos)\n";
        }
    }
}
