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

#### Example: Unique-ptr Binary Search Tree with insert, search and in-order traversal

```cpp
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
```

Expected output:

```text
In-order: 20 30 40 50 60 70 80 
contains 40: true, contains 55: false
```

In-order traversal visits `left -> node -> right`, printing keys in ascending sorted order while ignoring duplicate `30`.
