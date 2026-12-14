function makeFormatter(currency, decimals = 2) {
  return (amount) => `${currency} ${amount.toFixed(decimals)}`;
}
const eur = makeFormatter("EUR");
const jpy = makeFormatter("JPY", 0);
console.log(eur(12.5), eur(3));
console.log(jpy(1500.4));
