## Exercises

Do these on paper or in a text file. No coding environment is needed yet.

### Exercise 1: match the terms
Match each description to JDK, JRE or JVM.

a. Contains the compiler `javac`.
b. Loads and runs bytecode.
c. The JVM together with the standard class libraries.

### Exercise 2: order the steps
Put these steps in the correct order: *run `java App`*, *write `App.java`*, *the program prints its output*, *run `javac App.java`*.

### Exercise 3: why portable?
In two or three sentences, explain why the same `.class` file can run on Windows and on Linux.

### Exercise 4: what do you need?
For each person, say whether they need the JDK or only a runtime: (a) a student writing programs, (b) a user who only runs a finished Java application.

## Worked solutions

**Exercise 1.** a = JDK, b = JVM, c = JRE.

**Exercise 2.** 1) write `App.java`, 2) run `javac App.java`, 3) run `java App`, 4) the program prints its output.

**Exercise 3.** The compiler produces bytecode, not machine code for one processor. Each operating system has its own JVM that understands the same bytecode, so the same `.class` file runs on all of them.

**Exercise 4.** (a) needs the JDK because it contains the compiler. (b) only needs a runtime (a JRE or any JDK).
