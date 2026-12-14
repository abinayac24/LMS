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
