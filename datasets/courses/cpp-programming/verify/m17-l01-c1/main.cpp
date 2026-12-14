#include <iostream>
#include <string>
#include <string_view>

namespace billing {
    // Public API (would live in billing.hpp)
    struct Invoice {
        std::string customer;
        long subtotal_cents;
    };
    long calculate_total_cents(const Invoice& inv, int tax_percent);
}

namespace {
    // Internal helper with file-local linkage
    long round_pct(long amount, int pct) {
        return (amount * pct + 50) / 100;
    }
}

namespace billing {
    // Implementation (would live in billing.cpp)
    long calculate_total_cents(const Invoice& inv, int tax_percent) {
        return inv.subtotal_cents + round_pct(inv.subtotal_cents, tax_percent);
    }
}

int main() {
    billing::Invoice inv{"Acme Corp", 12500};
    std::cout << inv.customer << " total cents: "
              << billing::calculate_total_cents(inv, 18) << '\n';
}
