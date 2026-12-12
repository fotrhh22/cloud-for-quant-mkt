CREATE TABLE IF NOT EXISTS quant_mkt.faculty_biographies (
 faculty_id uuid PRIMARY KEY REFERENCES quant_mkt.faculty(id),
 text_en text NOT NULL CHECK(length(trim(text_en))>0),
 text_ko text NOT NULL CHECK(length(trim(text_ko))>0),
 model text NOT NULL,
 generated_at timestamptz NOT NULL,
 payload jsonb NOT NULL,
 updated_at timestamptz NOT NULL DEFAULT now()
);
