-- Increment F: true/false and multi-select questions.
--
-- Additive and idempotent. `correct_option` keeps its meaning as the first correct answer,
-- so every existing question, snapshot, result and test behaves exactly as before.
-- `correct_options` lists every correct answer; for a single-answer question it holds one
-- index, for a multi-select question it holds two or more.

ALTER TABLE questions ADD COLUMN IF NOT EXISTS correct_options INTEGER[];
UPDATE questions SET correct_options = ARRAY[correct_option] WHERE correct_options IS NULL;

ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS selected_options INTEGER[];
ALTER TABLE result_answers ADD COLUMN IF NOT EXISTS snapshot_correct_options INTEGER[];

UPDATE result_answers SET selected_options = ARRAY[selected_option] WHERE selected_options IS NULL;
UPDATE result_answers SET snapshot_correct_options = ARRAY[snapshot_correct_option]
    WHERE snapshot_correct_options IS NULL AND snapshot_correct_option IS NOT NULL;
