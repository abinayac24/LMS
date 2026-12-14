#include <iostream>

int main() {
    int ages[] = {4, 12, 35, 70};
    for (int age : ages) {
        double price;
        if (age < 5) {
            price = 0.0;
        } else if (age <= 17) {
            price = 6.5;
        } else if (age >= 65) {
            price = 7.0;
        } else {
            price = 12.0;
        }
        std::cout << "Age " << age << " pays " << price << '\n';
    }
}
