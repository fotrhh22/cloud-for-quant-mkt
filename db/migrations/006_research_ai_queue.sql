CREATE TABLE IF NOT EXISTS quant_mkt.research_ai_review_queue (
 work_key text NOT NULL,
 input_hash text NOT NULL,
 classifier_version text NOT NULL,
 status text NOT NULL CHECK (status IN ('pending','include','exclude','review')),
 payload jsonb NOT NULL,
 updated_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(work_key,input_hash,classifier_version)
);
