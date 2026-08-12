-- Content matching / QA-scoring schema for a K12 math content bank.
-- Target: MySQL 8+. Run this against your MySQL instance before seeding.

CREATE TABLE IF NOT EXISTS content_items (
    id            INT PRIMARY KEY,
    topic         VARCHAR(64)  NOT NULL,
    difficulty    VARCHAR(16)  NOT NULL,
    title         VARCHAR(255) NOT NULL,
    body          TEXT         NOT NULL,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_content_topic (topic)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS student_responses (
    id                INT PRIMARY KEY,
    student_ref       VARCHAR(32)  NOT NULL,
    error_description TEXT         NOT NULL,
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_response_student (student_ref)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS content_matches (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    response_id         INT NOT NULL,
    matched_content_id  INT NOT NULL,
    confidence_score    DECIMAL(5,4) NOT NULL,
    flagged_for_review  BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (response_id) REFERENCES student_responses(id),
    FOREIGN KEY (matched_content_id) REFERENCES content_items(id),
    INDEX idx_match_response (response_id),
    INDEX idx_match_flagged (flagged_for_review)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
