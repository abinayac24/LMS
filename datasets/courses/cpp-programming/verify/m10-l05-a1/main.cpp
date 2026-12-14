#include <iostream>
#include <map>
#include <queue>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

struct Task {
    int priority;
    std::string name;
    std::string tag;
};

struct TaskOrder {
    bool operator()(const Task& a, const Task& b) const {
        if (a.priority != b.priority) return a.priority < b.priority; // higher priority first
        return a.name > b.name; // smaller name first on tie
    }
};

int main() {
    std::vector<Task> incoming{
        {2, "backup_db", "ops"},
        {5, "fix_crash", "backend"},
        {5, "alert_oncall", "ops"},
        {3, "sync_metrics", "internal"},
        {1, "cleanup_logs", "ops"},
        {3, "patch_api", "backend"},
    };

    std::priority_queue<Task, std::vector<Task>, TaskOrder> pq(incoming.begin(), incoming.end());
    std::unordered_map<std::string, int> tag_counts;
    std::unordered_set<std::string> ignored{"internal"};

    std::cout << "Execution order:\n";
    while (!pq.empty()) {
        Task t = pq.top();
        pq.pop();
        std::cout << "  [P" << t.priority << "] " << t.name << " (" << t.tag << ")\n";
        if (!ignored.contains(t.tag)) {
            ++tag_counts[t.tag];
        }
    }

    std::map<std::string, int> sorted_counts(tag_counts.begin(), tag_counts.end());
    std::cout << "Tag totals:\n";
    for (const auto& [tag, cnt] : sorted_counts) {
        std::cout << "  " << tag << ": " << cnt << '\n';
    }
}
