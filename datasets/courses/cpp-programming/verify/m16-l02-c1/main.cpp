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
