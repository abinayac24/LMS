## Learning objectives

- practise declarations, conversions and operators,
- predict coercion results before running code,
- fix type-related bugs.

## Exercise 1 (beginner): Temperature converter

Store a Celsius temperature in a `const` and print it in Fahrenheit (`F = C * 9 / 5 + 32`) and Kelvin
(`K = C + 273.15`), each with one decimal.

## Exercise 2 (beginner): Predict first

Without running, write down what each line prints, then check with the solution.

```js
console.log(typeof "5" + 5);
console.log(3 > 2 > 1);
console.log("3" * "4");
console.log(null ?? "none", undefined || "none", 0 ?? "none");
```

Answers: `string5` (typeof binds tighter, then string + number); `false` (`3 > 2` is `true`, and `true > 1` compares
`1 > 1`); `12`; `none none 0`.

## Exercise 3 (intermediate): Time breakdown

Given `totalSeconds = 98765`, print it as days, hours, minutes and seconds using `Math.floor` and `%`.

## Exercise 4 (debugging): The shopping total that is too big

```js
const priceInput = "19.99";
const shippingInput = "5";
let total = priceInput + shippingInput;
console.log("Total: " + total);
```

It prints `Total: 19.995`. Both inputs are strings, so `+` concatenates them. Convert with `Number(...)` before adding
and format with `toFixed(2)`.

## Exercise 5 (advanced): Real-world scenario, safe settings

A configuration object may contain `{ timeout: 0, retries: undefined, name: "" }`. Write code that applies the
defaults `timeout = 30`, `retries = 3`, `name = "service"` but keeps any value the user set explicitly, including
`0` and `""`. Print the final settings. Then explain why `||` would be wrong here.

#### Example: Solution 1: temperature converter

```js
const celsius = 21.5;
const fahrenheit = celsius * 9 / 5 + 32;
const kelvin = celsius + 273.15;
console.log(`${celsius} C = ${fahrenheit.toFixed(1)} F`);
console.log(`${celsius} C = ${kelvin.toFixed(1)} K`);
```

Expected output:

```text
21.5 C = 70.7 F
21.5 C = 294.6 K
```

- 21.5 * 9 / 5 + 32 = 70.7; 21.5 + 273.15 = 294.65, which `toFixed(1)` shows as `294.6` here because 294.65 is stored
  as 294.649999..., a direct effect of floating-point representation.

#### Example: Solution 2: predict first

```js
console.log(typeof "5" + 5);
console.log(3 > 2 > 1);
console.log("3" * "4");
console.log(null ?? "none", undefined || "none", 0 ?? "none");
```

Expected output:

```text
string5
false
12
none none 0
```

- See the answers in the exercise text.

#### Example: Solution 3: time breakdown

```js
const totalSeconds = 98765;
const days = Math.floor(totalSeconds / 86400);
const hours = Math.floor((totalSeconds % 86400) / 3600);
const minutes = Math.floor((totalSeconds % 3600) / 60);
const seconds = totalSeconds % 60;
console.log(`${totalSeconds} s = ${days} d ${hours} h ${minutes} min ${seconds} s`);
```

Expected output:

```text
98765 s = 1 d 3 h 26 min 5 s
```

- 86400 seconds in a day: 98765 - 86400 = 12365 left; 12365 / 3600 = 3 hours, remainder 1565; 1565 / 60 = 26 minutes,
  remainder 5 seconds.

#### Example: Solution 4: fixed shopping total

```js
const priceInput = "19.99";
const shippingInput = "5";
const total = Number(priceInput) + Number(shippingInput);
console.log("Total: " + total.toFixed(2));
```

Expected output:

```text
Total: 24.99
```

- Converting both inputs to numbers first makes `+` add instead of concatenate.

#### Example: Solution 5: defaults with ??

```js
const userSettings = { timeout: 0, retries: undefined, name: "" };
const settings = {
  timeout: userSettings.timeout ?? 30,
  retries: userSettings.retries ?? 3,
  name: userSettings.name ?? "service",
};
console.log(settings);
const wrong = { timeout: userSettings.timeout || 30, name: userSettings.name || "service" };
console.log(wrong);
```

Expected output:

```text
{ timeout: 0, retries: 3, name: '' }
{ timeout: 30, name: 'service' }
```

- `??` only replaces `null`/`undefined`, so the explicit `0` and `""` survive.
- `||` replaces every falsy value, silently overriding the user's choices.
