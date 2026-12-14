from h import L, C, Q, A, M
from links import links

linear_trees = L("Linked Lists, Stacks, Queues and Binary Search Trees", 55, r"""
## Learning objectives

By the end of this lesson you will be able to:

- implement a singly linked list cleanly in modern C++ using `std::unique_ptr`,
- build and reason about a Binary Search Tree (BST) supporting insert, search, and in-order traversal,
- compare time and space complexities using Big-O notation ($O(1)$, $O(\log N)$, $O(N)$, $O(N \log N)$).

## Understanding data structures under the hood

Even though `std::vector`, `std::deque`, and `std::map` cover most daily tasks, understanding how classic structures work internally helps you choose the right container and pass technical interviews.

| Structure | Search | Insert | Delete | Notes |
|---|---|---|---|---|
| Dynamic array (`std::vector`) | $O(N)$ unsorted / $O(\log N)$ sorted | $O(1)$ amortized back, $O(N)$ middle | $O(N)$ middle | Best cache locality |
| Singly linked list | $O(N)$ | $O(1)$ at head / known node | $O(1)$ at head | Pointer overhead per node |
| Balanced BST (`std::map` / `set`) | $O(\log N)$ | $O(\log N)$ | $O(\log N)$ | Maintains sorted order |
| Hash table (`std::unordered_map`) | $O(1)$ avg | $O(1)$ avg | $O(1)$ avg | $O(N)$ worst-case on hash collisions |

## Modern ownership in pointer-based structures

Instead of raw `new Node` and manual recursive `delete` destructors (which risk leaking on exceptions), holding child pointers in `std::unique_ptr<Node>` guarantees automatic cleanup when the tree or list root is destroyed! Note: for deeply skewed linked lists with hundreds of thousands of nodes, an iterative destructor loop avoids stack overflow from recursive `unique_ptr` destruction.

## Real-world application and common mistakes

In-memory indexes, autocomplete tries, and compiler ASTs combine contiguous `std::vector` storage (for flat cache performance) with `std::unique_ptr`-owned tree nodes. Avoid using raw `new`/`delete` inside data-structure nodes without a destructor (causes leaks), and remember that an unbalanced BST degrades to $O(N)$ height on already-sorted input unless self-balancing (AVL / Red-Black, as in `std::map`) is used.
""", code=[
    C("Unique-ptr Binary Search Tree with insert, search and in-order traversal", r"""
#include <iostream>
#include <memory>

class IntBST {
    struct Node {
        int key;
        std::unique_ptr<Node> left;
        std::unique_ptr<Node> right;
        explicit Node(int k) : key(k) {}
    };

    std::unique_ptr<Node> root_;

    static void insert_node(std::unique_ptr<Node>& cur, int key) {
        if (!cur) {
            cur = std::make_unique<Node>(key);
            return;
        }
        if (key < cur->key) insert_node(cur->left, key);
        else if (key > cur->key) insert_node(cur->right, key);
    }

    static bool contains_node(const Node* cur, int key) {
        while (cur) {
            if (key == cur->key) return true;
            cur = (key < cur->key) ? cur->left.get() : cur->right.get();
        }
        return false;
    }

    static void inorder_node(const Node* cur) {
        if (!cur) return;
        inorder_node(cur->left.get());
        std::cout << cur->key << ' ';
        inorder_node(cur->right.get());
    }

public:
    void insert(int key) { insert_node(root_, key); }
    bool contains(int key) const { return contains_node(root_.get(), key); }
    void print_sorted() const {
        inorder_node(root_.get());
        std::cout << '\n';
    }
};

int main() {
    IntBST bst;
    for (int k : {50, 30, 70, 20, 40, 60, 80, 30}) bst.insert(k);
    std::cout << "In-order: ";
    bst.print_sorted();
    std::cout << std::boolalpha << "contains 40: " << bst.contains(40)
              << ", contains 55: " << bst.contains(55) << '\n';
}
""", r"""
In-order: 20 30 40 50 60 70 80 
contains 40: true, contains 55: false
""", "In-order traversal visits `left -> node -> right`, printing keys in ascending sorted order while ignoring duplicate `30`."),
], links=links("list", "algorithm"))

graphs_algo = L("Graphs, BFS/DFS Traversals and Algorithm Complexity", 50, r"""
## Learning objectives

By the end of this lesson you will be able to:

- represent sparse graphs with an adjacency list (`std::vector<std::vector<int>>`),
- traverse graphs using Breadth-First Search (BFS with `std::queue`) for shortest unweighted paths and Depth-First Search (DFS) for reachability/cycles,
- implement $O(N \log N)$ merge sort or quick-partition algorithms and analyze Big-O cost.

## Adjacency lists, BFS, and DFS

Most real-world graphs (road networks, dependency graphs, social graphs) are sparse, making an adjacency list $O(V + E)$ far more memory-efficient than a $V \times V$ matrix ($O(V^2)$).
- **BFS** explores nodes layer by layer using a FIFO `std::queue`, guaranteeing the **shortest path** (fewest edges) in an unweighted graph.
- **DFS** explores as deep as possible along each branch before backtracking, ideal for topological sorting, cycle detection, and connected components.

## Real-world application and common mistakes

Package managers (CMake, npm, Cargo) model target dependencies as directed graphs and run DFS/topological sort to determine build order and catch circular dependencies. Shortest-path routers use BFS for unweighted hops and Dijkstra for weighted edges.

Always mark a node `visited` **when pushing it onto the BFS queue**, not when popping it — otherwise the same node gets pushed multiple times by common neighbours! Also guard array lookups (`adj[u]`) on empty graphs (`adj.empty()`) and watch for disconnected components where DFS started from node `0` does not visit every vertex unless looped over all `0..V-1`. When analysing iterative vs recursive DFS, keep in mind that very deep graphs (chains of 100,000+ vertices) can overflow the call stack under recursive DFS, so an explicit `std::stack` is safer in production.
""", code=[
    C("BFS shortest path and DFS traversal on an adjacency list", r"""
#include <iostream>
#include <queue>
#include <vector>

std::vector<int> bfs_distances(const std::vector<std::vector<int>>& adj, int start) {
    std::vector<int> dist(adj.size(), -1);
    std::queue<int> q;
    dist[start] = 0;
    q.push(start);
    while (!q.empty()) {
        int u = q.front();
        q.pop();
        for (int v : adj[u]) {
            if (dist[v] == -1) {
                dist[v] = dist[u] + 1;
                q.push(v);
            }
        }
    }
    return dist;
}

void dfs(const std::vector<std::vector<int>>& adj, int u, std::vector<bool>& vis) {
    vis[u] = true;
    std::cout << u << ' ';
    for (int v : adj[u]) {
        if (!vis[v]) dfs(adj, v, vis);
    }
}

int main() {
    std::vector<std::vector<int>> adj(6);
    auto add_edge = [&](int a, int b) { adj[a].push_back(b); adj[b].push_back(a); };
    add_edge(0, 1); add_edge(0, 2); add_edge(1, 3); add_edge(2, 4); add_edge(4, 5);

    auto dist = bfs_distances(adj, 0);
    std::cout << "BFS distances from 0:";
    for (int d : dist) std::cout << ' ' << d;
    std::cout << '\n';

    std::vector<bool> vis(adj.size(), false);
    std::cout << "DFS order from 0: ";
    dfs(adj, 0, vis);
    std::cout << '\n';
}
""", r"""
BFS distances from 0: 0 1 1 2 2 3
DFS order from 0: 0 1 3 2 4 5 
""", "`dist` starts at `-1` (unvisited), serving as both the visited flag and shortest edge distance from node `0`."),
], links=links("algorithm", "pq"))

practice = L("Practice: Data Structures and Algorithms", 55, r"""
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
""", code=[
    C("B1/I1/I2 solutions: bracket checker, list reversal, merge sort", r"""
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
""", r"""
([{}]): true, ([)]: false
Reversed list: 4 3 2 1
Merge sorted: 3 9 10 27 38 43 82
""", "Iterative `unique_ptr` list reversal uses zero extra memory and cleans up automatically when `head` leaves scope."),
])

quiz = L("Quiz: Data Structures and Algorithms", 20, r"""
## Learning objectives

- Assess your knowledge of Big-O complexity, BSTs, linked lists, stacks, and graph traversals.
""", quiz=[
    Q("mcq", "Which traversal algorithm guarantees finding the shortest path (fewest edges) in an unweighted graph?", 1,
      "Breadth-First Search visits nodes in non-decreasing order of edge distance from the start node.",
      options=["Depth-First Search", "Breadth-First Search", "In-order traversal", "Binary search"]),
    Q("mcq", "What is the time complexity of merge sort on $N$ elements in the worst case?", 2,
      "Merge sort splits the array $\\log_2 N$ times and performs $O(N)$ linear merges at each level, giving $O(N \\log N)$ in all cases.",
      options=["O(N)", "O(log N)", "O(N log N)", "O(N^2)"]),
    Q("truefalse", "An in-order traversal of a Binary Search Tree visits keys in sorted ascending order.", True,
      "Visiting left subtree, current node, then right subtree yields all keys in non-decreasing order."),
    Q("fill", "Which STL container adapter uses LIFO (last-in, first-out) order, ideal for bracket matching?", "std::stack",
      "`std::stack` pushes and pops from the top in $O(1)$ time."),
    Q("short", "Why should BFS mark a node as visited when *enqueuing* it rather than when *dequeuing* it?",
      "Marking on enqueue prevents multiple neighbours from pushing the same unvisited node onto the queue repeatedly.",
      "This keeps queue size bounded by $O(V)$ instead of blowing up on dense graphs."),
    Q("mcq", "What is the worst-case search complexity of an unbalanced Binary Search Tree if keys `{1, 2, 3, ..., N}` are inserted in sorted order?", 2,
      "Inserting sorted keys creates a degenerate chain of height N, turning search into linear $O(N)$ time unless the tree rebalances.",
      options=["O(1)", "O(log N)", "O(N)", "O(N log N)"]),
])

assignment = L("Assignment: Weighted Shortest-Path Router (Dijkstra)", 60, r"""
## Learning objectives

By the end of this assignment you will be able to:

- model a weighted directed/undirected network using an adjacency list of `(neighbor, weight)` pairs,
- implement Dijkstra's shortest-path algorithm with a min-heap `std::priority_queue`,
- reconstruct and print both shortest distances and the actual path from source to destination.

## Design and edge-case notes

Represent edge weights as positive integers and unreachable distances as `INF = std::numeric_limits<int>::max()`. Remember to skip stale priority-queue entries (`if (d > dist[u]) continue;`) so each vertex is relaxed cleanly in $O((V + E) \log V)$ time. Also verify unreachable nodes are reported cleanly instead of crashing during path reconstruction.
""", assignment=A(
    "Weighted Shortest-Path Router",
    r"""
Implement Dijkstra's algorithm on a 6-node city/network graph using `std::priority_queue`, compute shortest travel costs from node `0`, reconstruct the optimal path from `0` to `5`, and verify unreachable node `6` is handled cleanly.
""",
    [
        "Store weighted edges in `std::vector<std::vector<std::pair<int, int>>>` (neighbour, cost).",
        "Use a min-heap `std::priority_queue<std::pair<int, int>, ..., std::greater<>>` holding `(distance, node)`.",
        "Track `parent` indices to reconstruct the exact path from source to destination.",
        "Skip stale queue items with `if (d > dist[u]) continue;`.",
        "Handle an isolated/unreachable vertex gracefully (`unreachable`).",
    ],
    [("Weighted adjacency list representation", 20), ("Correct Dijkstra min-heap relaxation", 35),
     ("Stale-entry guard", 15), ("Path reconstruction", 20), ("Unreachable node handling & clean compile", 10)],
    ["Store `(dist, node)` (distance first!) in `std::pair<int, int>` so `std::greater<>` orders by smallest distance automatically."],
    C("Dijkstra router reference solution", r"""
#include <algorithm>
#include <iostream>
#include <limits>
#include <queue>
#include <utility>
#include <vector>

struct DijkstraResult {
    std::vector<int> dist;
    std::vector<int> parent;
};

DijkstraResult dijkstra(const std::vector<std::vector<std::pair<int, int>>>& adj, int src) {
    constexpr int INF = std::numeric_limits<int>::max();
    std::vector<int> dist(adj.size(), INF);
    std::vector<int> parent(adj.size(), -1);
    using State = std::pair<int, int>;
    std::priority_queue<State, std::vector<State>, std::greater<State>> pq;

    dist[src] = 0;
    pq.push({0, src});

    while (!pq.empty()) {
        auto [d, u] = pq.top();
        pq.pop();
        if (d > dist[u]) continue;
        for (auto [v, w] : adj[u]) {
            if (dist[u] + w < dist[v]) {
                dist[v] = dist[u] + w;
                parent[v] = u;
                pq.push({dist[v], v});
            }
        }
    }
    return {dist, parent};
}

int main() {
    std::vector<std::vector<std::pair<int, int>>> adj(7); // node 6 isolated
    auto link = [&](int a, int b, int w) {
        adj[a].push_back({b, w});
        adj[b].push_back({a, w});
    };
    link(0, 1, 4); link(0, 2, 2); link(2, 1, 1);
    link(1, 3, 5); link(2, 3, 8); link(2, 4, 10);
    link(3, 4, 2); link(3, 5, 6); link(4, 5, 2);

    auto res = dijkstra(adj, 0);
    constexpr int INF = std::numeric_limits<int>::max();
    for (std::size_t i = 0; i < res.dist.size(); ++i) {
        std::cout << "0 -> " << i << ": ";
        if (res.dist[i] == INF) std::cout << "unreachable\n";
        else std::cout << res.dist[i] << '\n';
    }

    std::vector<int> path;
    for (int cur = 5; cur != -1; cur = res.parent[cur]) path.push_back(cur);
    std::reverse(path.begin(), path.end());
    std::cout << "Shortest path 0->5:";
    for (int n : path) std::cout << ' ' << n;
    std::cout << '\n';
}
""", r"""
0 -> 0: 0
0 -> 1: 3
0 -> 2: 2
0 -> 3: 8
0 -> 4: 10
0 -> 5: 12
0 -> 6: unreachable
Shortest path 0->5: 0 2 1 3 4 5
""", "Finds shortest path `0 -> 2 -> 1 -> 3 -> 4 -> 5` with total cost `12`, and reports isolated node `6` as `unreachable`."),
))

MODULE = M("Data Structures and Algorithms in C++",
           "Big-O analysis, linked lists, stacks, binary search trees, graph BFS/DFS, merge sort and Dijkstra.",
           [linear_trees, graphs_algo], [practice], [quiz, assignment])
