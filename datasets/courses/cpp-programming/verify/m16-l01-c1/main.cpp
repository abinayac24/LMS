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
