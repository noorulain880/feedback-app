-- Runs once, when the database volume is empty.
CREATE TABLE IF NOT EXISTS feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    category VARCHAR(20) NOT NULL DEFAULT 'Other',
    course VARCHAR(50) NOT NULL DEFAULT 'DevOps',
    rating TINYINT NOT NULL DEFAULT 3,
    helpful INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- One sample row so the page is not empty on first start.
INSERT INTO feedback (name, message, category, course, rating)
VALUES ('Admin', 'Welcome to the Feedback Board!', 'Other', 'DevOps', 5);