const totalSeconds = 98765;
const days = Math.floor(totalSeconds / 86400);
const hours = Math.floor((totalSeconds % 86400) / 3600);
const minutes = Math.floor((totalSeconds % 3600) / 60);
const seconds = totalSeconds % 60;
console.log(`${totalSeconds} s = ${days} d ${hours} h ${minutes} min ${seconds} s`);
