## Exercises

### Exercise 1: shopping list
Create a `List<String>` with `"milk"`, `"eggs"`, `"bread"`. Remove `"eggs"`, add `"rice"` and print the list.

### Exercise 2: unique numbers
From `{3, 1, 3, 2, 1}`, print how many different numbers there are.

### Exercise 3: word counter
Count how often each word appears in `"to be or not to be"` and print the counts in alphabetical order.

### Exercise 4: students and marks
Store `Ana=82`, `Ravi=75`, `Mia=90` in a `TreeMap`. Print the name of the student with the highest mark.

## Worked solutions

**Exercise 1.**

```java
import java.util.ArrayList;
import java.util.List;

public class Shopping {
    public static void main(String[] args) {
        List<String> items = new ArrayList<>(List.of("milk", "eggs", "bread"));
        items.remove("eggs");
        items.add("rice");
        System.out.println(items);
    }
}
```

Output: `[milk, bread, rice]`

**Exercise 2.**

```java
import java.util.HashSet;
import java.util.Set;

public class Unique {
    public static void main(String[] args) {
        int[] data = {3, 1, 3, 2, 1};
        Set<Integer> set = new HashSet<>();
        for (int n : data) {
            set.add(n);
        }
        System.out.println(set.size());
    }
}
```

Output: `3`

**Exercise 3.**

```java
import java.util.Map;
import java.util.TreeMap;

public class WordCount {
    public static void main(String[] args) {
        Map<String, Integer> count = new TreeMap<>();
        for (String w : "to be or not to be".split(" ")) {
            count.put(w, count.getOrDefault(w, 0) + 1);
        }
        System.out.println(count);
    }
}
```

Output: `{be=2, not=1, or=1, to=2}`

**Exercise 4.**

```java
import java.util.Map;
import java.util.TreeMap;

public class TopStudent {
    public static void main(String[] args) {
        Map<String, Integer> marks = new TreeMap<>();
        marks.put("Ana", 82);
        marks.put("Ravi", 75);
        marks.put("Mia", 90);

        String best = null;
        int bestMark = -1;
        for (Map.Entry<String, Integer> e : marks.entrySet()) {
            if (e.getValue() > bestMark) {
                bestMark = e.getValue();
                best = e.getKey();
            }
        }
        System.out.println(best + " " + bestMark);
    }
}
```

Output: `Mia 90`
