SELECT 'It''s raining'               AS doubled_quote,
       $$She said "it's fine"$$       AS dollar_quoted,
       'Data' || 'base'               AS concatenated,
       7 / 2                          AS integer_division,
       7 / 2.0                        AS numeric_division,
       7 % 2                          AS remainder;
