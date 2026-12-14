## Learning objectives

By the end of this assignment you will be able to:

- model a weighted directed/undirected network using an adjacency list of `(neighbor, weight)` pairs,
- implement Dijkstra's shortest-path algorithm with a min-heap `std::priority_queue`,
- reconstruct and print both shortest distances and the actual path from source to destination.

## Design and edge-case notes

Represent edge weights as positive integers and unreachable distances as `INF = std::numeric_limits<int>::max()`. Remember to skip stale priority-queue entries (`if (d > dist[u]) continue;`) so each vertex is relaxed cleanly in $O((V + E) \log V)$ time. Also verify unreachable nodes are reported cleanly instead of crashing during path reconstruction.

## Assignment: Weighted Shortest-Path Router

Implement Dijkstra's algorithm on a 6-node city/network graph using `std::priority_queue`, compute shortest travel costs from node `0`, reconstruct the optimal path from `0` to `5`, and verify unreachable node `6` is handled cleanly.

### Requirements

1. Store weighted edges in `std::vector<std::vector<std::pair<int, int>>>` (neighbour, cost).
2. Use a min-heap `std::priority_queue<std::pair<int, int>, ..., std::greater<>>` holding `(distance, node)`.
3. Track `parent` indices to reconstruct the exact path from source to destination.
4. Skip stale queue items with `if (d > dist[u]) continue;`.
5. Handle an isolated/unreachable vertex gracefully (`unreachable`).

### Evaluation criteria (100 points)

| Criterion | Points |
|---|---|
| Weighted adjacency list representation | 20 |
| Correct Dijkstra min-heap relaxation | 35 |
| Stale-entry guard | 15 |
| Path reconstruction | 20 |
| Unreachable node handling & clean compile | 10 |

### Hints

- Store `(dist, node)` (distance first!) in `std::pair<int, int>` so `std::greater<>` orders by smallest distance automatically.

---

### Reference solution

Attempt the assignment before reading this solution.

#### Reference solution: Dijkstra router reference solution

```cpp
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
```

Expected output:

```text
0 -> 0: 0
0 -> 1: 3
0 -> 2: 2
0 -> 3: 8
0 -> 4: 10
0 -> 5: 12
0 -> 6: unreachable
Shortest path 0->5: 0 2 1 3 4 5
```

Finds shortest path `0 -> 2 -> 1 -> 3 -> 4 -> 5` with total cost `12`, and reports isolated node `6` as `unreachable`.
