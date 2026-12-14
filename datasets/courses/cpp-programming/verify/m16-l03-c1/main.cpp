#include <iostream>
#include <memory>
#include <stack>
#include <string_view>
#include <vector>

bool balanced(std::string_view s) {
    std::stack<char> st;
    for (char ch : s) {
        if (ch == '(' || ch == '[' || ch == '{') st.push(ch);
        else {
            if (st.empty()) return false;
            char top = st.top();
            st.pop();
            if ((ch == ')' && top != '(') || (ch == ']' && top != '[') || (ch == '}' && top != '{'))
                return false;
        }
    }
    return st.empty();
}

struct ListNode {
    int val;
    std::unique_ptr<ListNode> next;
};

std::unique_ptr<ListNode> reverse_list(std::unique_ptr<ListNode> head) {
    std::unique_ptr<ListNode> prev;
    while (head) {
        auto nxt = std::move(head->next);
        head->next = std::move(prev);
        prev = std::move(head);
        head = std::move(nxt);
    }
    return prev;
}

void merge_sort(std::vector<int>& a, std::size_t l, std::size_t r) {
    if (r - l <= 1) return;
    std::size_t m = l + (r - l) / 2;
    merge_sort(a, l, m);
    merge_sort(a, m, r);
    std::vector<int> tmp;
    tmp.reserve(r - l);
    std::size_t i = l, j = m;
    while (i < m && j < r) tmp.push_back(a[i] <= a[j] ? a[i++] : a[j++]);
    while (i < m) tmp.push_back(a[i++]);
    while (j < r) tmp.push_back(a[j++]);
    for (std::size_t k = 0; k < tmp.size(); ++k) a[l + k] = tmp[k];
}

int main() {
    std::cout << std::boolalpha << "([{}]): " << balanced("([{}])")
              << ", ([)]: " << balanced("([)]") << '\n';

    std::unique_ptr<ListNode> head;
    for (int x : {4, 3, 2, 1}) head = std::make_unique<ListNode>(ListNode{x, std::move(head)});
    head = reverse_list(std::move(head));
    std::cout << "Reversed list:";
    for (auto* p = head.get(); p; p = p->next.get()) std::cout << ' ' << p->val;
    std::cout << '\n';

    std::vector<int> v{38, 27, 43, 3, 9, 82, 10};
    merge_sort(v, 0, v.size());
    std::cout << "Merge sorted:";
    for (int x : v) std::cout << ' ' << x;
    std::cout << '\n';
}
