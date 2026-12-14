CREATE TABLE articles (
    article_id integer PRIMARY KEY,
    title      text NOT NULL,
    tags       text[] NOT NULL DEFAULT '{}',
    meta       jsonb
);

INSERT INTO articles VALUES
    (1, 'Intro to SQL',  ARRAY['sql', 'beginner'], '{"words": 1200, "author": {"name": "Asha"}}'),
    (2, 'Indexing',      '{sql,performance}',      '{"words": 2400, "author": {"name": "Ben"}, "draft": true}'),
    (3, 'Python basics', '{python}',               '{"words": 900}');

SELECT title, tags[1] AS first_tag, array_length(tags, 1) AS n_tags
FROM articles
WHERE 'sql' = ANY (tags)
ORDER BY article_id;

SELECT title,
       (meta ->> 'words')::integer       AS words,
       meta #>> '{author,name}'          AS author,
       meta ? 'draft'                    AS has_draft_flag
FROM articles
ORDER BY article_id;

SELECT article_id, unnest(tags) AS tag
FROM articles
ORDER BY article_id, tag;
