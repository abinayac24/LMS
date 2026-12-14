## Learning objectives

- Assess your knowledge of Big-O complexity, BSTs, linked lists, stacks, and graph traversals.

## Questions

**Q1.** *(Multiple choice (one answer))* Which traversal algorithm guarantees finding the shortest path (fewest edges) in an unweighted graph?

- A. Depth-First Search
- B. Breadth-First Search
- C. In-order traversal
- D. Binary search

**Q2.** *(Multiple choice (one answer))* What is the time complexity of merge sort on $N$ elements in the worst case?

- A. O(N)
- B. O(log N)
- C. O(N log N)
- D. O(N^2)

**Q3.** *(True or false)* An in-order traversal of a Binary Search Tree visits keys in sorted ascending order.

- True
- False

**Q4.** *(Fill in the blank)* Which STL container adapter uses LIFO (last-in, first-out) order, ideal for bracket matching?

**Q5.** *(Short answer)* Why should BFS mark a node as visited when *enqueuing* it rather than when *dequeuing* it?

**Q6.** *(Multiple choice (one answer))* What is the worst-case search complexity of an unbalanced Binary Search Tree if keys `{1, 2, 3, ..., N}` are inserted in sorted order?

- A. O(1)
- B. O(log N)
- C. O(N)
- D. O(N log N)

---

## Answer key

Try every question before reading this part.

**Q1.** B (Breadth-First Search)  
Breadth-First Search visits nodes in non-decreasing order of edge distance from the start node.

**Q2.** C (O(N log N))  
Merge sort splits the array $\log_2 N$ times and performs $O(N)$ linear merges at each level, giving $O(N \log N)$ in all cases.

**Q3.** True  
Visiting left subtree, current node, then right subtree yields all keys in non-decreasing order.

**Q4.** std::stack  
`std::stack` pushes and pops from the top in $O(1)$ time.

**Q5.** Marking on enqueue prevents multiple neighbours from pushing the same unvisited node onto the queue repeatedly.  
This keeps queue size bounded by $O(V)$ instead of blowing up on dense graphs.

**Q6.** C (O(N))  
Inserting sorted keys creates a degenerate chain of height N, turning search into linear $O(N)$ time unless the tree rebalances.
