-- Increment G: fill-in, short answer, matching and ordering questions.
--
-- Additive and idempotent. Text and pair answers live beside the option columns, so every
-- existing question, attempt and result is untouched.

ALTER TABLE questions ADD COLUMN IF NOT EXISTS accepted_answers TEXT[];
ALTER TABLE questions ADD COLUMN IF NOT EXISTS match_pairs JSONB;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS correct_order INTEGER[];

ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS answer_text TEXT;
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS answer_json JSONB;
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_accepted_answers TEXT[];
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_match_pairs JSONB;
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_correct_order INTEGER[];
