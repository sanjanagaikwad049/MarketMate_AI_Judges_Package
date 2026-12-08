-- MySQL 8 schema reference. The supplied local demo runs on SQLite by default
-- for zero-setup judging. Use InnoDB and adapt INTEGER AUTOINCREMENT to AUTO_INCREMENT.
CREATE DATABASE IF NOT EXISTS marketmate_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE marketmate_ai;
-- Tables are created automatically by the demo app in marketmate_demo.db.
-- This file documents the intended production MySQL entities:
-- users, businesses, products, campaigns, generated_content, customer_segments,
-- promotional_offers, campaign_analytics, ai_recommendations, subscriptions.
-- See README for MySQL migration notes.
