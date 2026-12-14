## Learning objectives

- Test your understanding of access specifiers, `const` methods, member initializer lists, constructors, and destructors.

## Questions

**Q1.** *(Multiple choice (one answer))* What is the only language difference between `struct` and `class` in C++?

- A. struct cannot have member functions
- B. Default access is public in struct and private in class
- C. struct lives on the stack and class on the heap
- D. class cannot have constructors

**Q2.** *(Multiple choice (one answer))* Why should constructors prefer member initializer lists over assignments inside the constructor body?

- A. They bypass access specifiers
- B. They prevent destructors from running
- C. They avoid redundant default-initialization and support const/reference fields
- D. They allow skipping the class semicolon

**Q3.** *(True or false)* Marking a member function `const` lets it be called on a `const` object or `const&` parameter.

- True
- False

**Q4.** *(Predict the output)* In what order are `a` and `b` destroyed at the end of `{}`?

```cpp
{
    Task a("First");
    Task b("Second");
}
```

**Q5.** *(Short answer)* What keyword marks a single-argument constructor so it will not be called implicitly for type conversions?

**Q6.** *(Multiple choice (one answer))* In what order are data members initialized by a constructor's member initializer list?

- A. Alphabetical order by member name
- B. The order members are declared in the class
- C. The order written after the colon :
- D. Reverse order of declaration

**Q7.** *(Fill in the blank)* Which C++17 syntax lets you define and initialize a class-wide static counter directly inside the class definition?

---

## Answer key

Try every question before reading this part.

**Q1.** B (Default access is public in struct and private in class)  
`struct` defaults to `public` members and inheritance; `class` defaults to `private`.

**Q2.** C (They avoid redundant default-initialization and support const/reference fields)  
Initializer lists construct members directly without default-initializing first, and are required for `const` and reference members.

**Q3.** True  
Only `const`-qualified member functions may be invoked through a `const` object or reference.

**Q4.** 1  
Local automatic objects are destroyed in reverse order of construction: `b` first, then `a`.

**Q5.** explicit  
Adding `explicit` prevents unintended implicit conversions like `func("hello")` silently constructing a temporary object.

**Q6.** B (The order members are declared in the class)  
C++ always initializes members in the exact order they are declared inside the class body, regardless of initializer-list order.

**Q7.** inline static  
`inline static int next_id_ = 0;` avoids needing a separate out-of-class definition in a `.cpp` file.
