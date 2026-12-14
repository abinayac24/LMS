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

#### Example: BFS shortest path and DFS traversal on an adjacency list

```cpp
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
```

Expected output:

```text
BFS distances from 0: 0 1 1 2 2 3
DFS order from 0: 0 1 3 2 4 5 
```

`dist` starts at `-1` (unvisited), serving as both the visited flag and shortest edge distance from node `0`.
