CREATE TABLE accounts (
    acct_id integer PRIMARY KEY,
    owner   text    NOT NULL,
    tier    text    NOT NULL,
    balance integer NOT NULL
);

CREATE TABLE bonuses (
    tier  text PRIMARY KEY,
    bonus integer NOT NULL
);

INSERT INTO accounts VALUES (1, 'Asha', 'gold', 1000), (2, 'Bilal', 'silver', 400), (3, 'Cara', 'closed', 0);
INSERT INTO bonuses VALUES ('gold', 250), ('silver', 50);

UPDATE accounts a
SET balance = a.balance + b.bonus
FROM bonuses b
WHERE a.tier = b.tier
RETURNING a.acct_id, a.owner, a.balance;

DELETE FROM accounts
WHERE tier = 'closed'
RETURNING acct_id, owner;

SELECT acct_id, owner, tier, balance FROM accounts ORDER BY acct_id;
