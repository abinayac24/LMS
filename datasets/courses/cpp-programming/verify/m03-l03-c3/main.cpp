#include <iostream>

int main() {
    double balance = 100.0;
    int choice;
    do {
        std::cout << "1) deposit  2) withdraw  3) show  0) quit\n";
        std::cin >> choice;
        switch (choice) {
            case 1: {
                double amount;
                std::cin >> amount;
                balance += amount;
                break;
            }
            case 2: {
                double amount;
                std::cin >> amount;
                if (amount > balance) {
                    std::cout << "insufficient funds\n";
                } else {
                    balance -= amount;
                }
                break;
            }
            case 3:
                std::cout << "balance " << balance << '\n';
                break;
            case 0:
                std::cout << "bye\n";
                break;
            default:
                std::cout << "unknown option\n";
        }
    } while (choice != 0);
}
