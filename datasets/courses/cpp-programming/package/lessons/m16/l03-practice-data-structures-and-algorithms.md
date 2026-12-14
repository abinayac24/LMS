## Learning objectives

By the end of this practice lesson you will be able to:

- implement linked-list reversal, bracket matching, and merge sort from scratch,
- apply BFS/DFS to grid and graph problems,
- identify quadratic $O(N^2)$ pitfalls and BFS duplicate-enqueue bugs.

## Beginner

**B1. Balanced brackets with stack.** Use `std::stack<char>` to verify whether `"([{}])"` and `"([)]"` have balanced brackets.

## Intermediate

**I1. Singly linked list reversal.** Build a `unique_ptr`-backed singly linked list `1 -> 2 -> 3 -> 4`, reverse it iteratively in $O(N)$ time and $O(1)$ extra space, and print it.

**I2. Merge sort.** Implement $O(N \log N)$ bottom-up or top-down `merge_sort` on `std::vector<int>`.

## Advanced

**A1. Shortest path in a 2D grid.** Given a 4x4 grid with walls `'#'` and open cells `'.'`, find the shortest number of steps from `(0,0)` to `(3,3)` using BFS.

## Debugging exercise

```cpp
// Inside BFS:
int u = q.front(); q.pop();
visited[u] = true; // BUG: marked on pop instead of push!
for (int v : adj[u]) if (!visited[v]) q.push(v);
```

**What is wrong?** If two nodes at distance 1 both share neighbour `v`, neither sees `visited[v]` as `true` yet, so `v` is pushed twice (exponentially blowing up dense graphs!). Always set `visited[v] = true;` right before `q.push(v);`.

## Real-world scenario: route planning & dependency checks

Navigation engines use Dijkstra (`std::priority_queue`) on weighted road graphs, while build systems run topological sort on directed acyclic graphs to parallelize independent compile steps. Mastering Big-O analysis helps you spot hidden $O(N^2)$ loops (such as calling `std::vector::insert` at index 0 inside a loop) before they hit production data sizes.

## Self-check extension

Implement exercise A1 (4x4 grid BFS) using a queue of `std::pair<int, int>` coordinates and verify it returns `6` steps on an unobstructed 4x4 grid.

#### Example: B1/I1/I2 solutions: bracket checker, list reversal, merge sort

```cpp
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
```

Expected output:

```text
([{}]): true, ([)]: false
Reversed list: 4 3 2 1
Merge sorted: 3 9 10 27 38 43 82
```

Iterative `unique_ptr` list reversal uses zero extra memory and cleans up automatically when `head` leaves scope.
