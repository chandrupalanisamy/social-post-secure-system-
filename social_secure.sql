-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1:3306
-- Generation Time: Apr 22, 2026 at 06:15 AM
-- Server version: 9.1.0
-- PHP Version: 8.3.14

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `social_secure`
--

-- --------------------------------------------------------

--
-- Table structure for table `comments`
--

DROP TABLE IF EXISTS `comments`;
CREATE TABLE IF NOT EXISTS `comments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `post_id` int NOT NULL,
  `user_id` int NOT NULL,
  `content` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `post_id` (`post_id`),
  KEY `user_id` (`user_id`)
) ENGINE=MyISAM DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Table structure for table `friends`
--

DROP TABLE IF EXISTS `friends`;
CREATE TABLE IF NOT EXISTS `friends` (
  `id` int NOT NULL AUTO_INCREMENT,
  `sender_id` int NOT NULL,
  `receiver_id` int NOT NULL,
  `status` enum('pending','accepted','rejected') COLLATE utf8mb4_unicode_ci DEFAULT 'pending',
  `type` enum('public','private') COLLATE utf8mb4_unicode_ci DEFAULT 'public',
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `unique_friendship` (`sender_id`,`receiver_id`),
  KEY `receiver_id` (`receiver_id`)
) ENGINE=MyISAM AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `friends`
--

INSERT INTO `friends` (`id`, `sender_id`, `receiver_id`, `status`, `type`, `created_at`) VALUES
(1, 2, 3, 'accepted', 'private', '2026-04-20 15:34:58'),
(2, 3, 1, 'pending', 'public', '2026-04-20 15:39:48'),
(3, 3, 4, 'pending', 'public', '2026-04-20 15:40:02'),
(4, 3, 5, 'pending', 'public', '2026-04-20 15:40:03'),
(5, 3, 6, 'pending', 'public', '2026-04-20 15:40:05'),
(6, 2, 4, 'pending', 'public', '2026-04-20 16:19:12'),
(7, 2, 1, 'pending', 'private', '2026-04-20 16:24:36'),
(8, 2, 5, 'pending', 'private', '2026-04-20 16:28:46');

-- --------------------------------------------------------

--
-- Table structure for table `likes`
--

DROP TABLE IF EXISTS `likes`;
CREATE TABLE IF NOT EXISTS `likes` (
  `id` int NOT NULL AUTO_INCREMENT,
  `post_id` int NOT NULL,
  `user_id` int NOT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `unique_like` (`post_id`,`user_id`),
  KEY `user_id` (`user_id`)
) ENGINE=MyISAM AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `likes`
--

INSERT INTO `likes` (`id`, `post_id`, `user_id`, `created_at`) VALUES
(1, 1, 2, '2026-04-20 16:36:03');

-- --------------------------------------------------------

--
-- Table structure for table `messages`
--

DROP TABLE IF EXISTS `messages`;
CREATE TABLE IF NOT EXISTS `messages` (
  `id` int NOT NULL AUTO_INCREMENT,
  `sender_id` int NOT NULL,
  `receiver_id` int NOT NULL,
  `content` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `sender_id` (`sender_id`),
  KEY `receiver_id` (`receiver_id`)
) ENGINE=MyISAM AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `messages`
--

INSERT INTO `messages` (`id`, `sender_id`, `receiver_id`, `content`, `created_at`) VALUES
(1, 2, 3, 'hii', '2026-04-20 15:55:00');

-- --------------------------------------------------------

--
-- Table structure for table `posts`
--

DROP TABLE IF EXISTS `posts`;
CREATE TABLE IF NOT EXISTS `posts` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `content` text COLLATE utf8mb4_unicode_ci,
  `image_path` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `privacy` enum('public','private') COLLATE utf8mb4_unicode_ci DEFAULT 'public',
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  `expires_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `user_id` (`user_id`)
) ENGINE=MyISAM AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `posts`
--

INSERT INTO `posts` (`id`, `user_id`, `content`, `image_path`, `privacy`, `created_at`, `expires_at`) VALUES
(1, 2, 'brizzy wind', 'uploads/bg3.jpg', 'public', '2026-04-20 16:35:57', NULL);

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
CREATE TABLE IF NOT EXISTS `users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `email` varchar(120) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `pixel_pattern` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `bio` text COLLATE utf8mb4_unicode_ci,
  `avatar` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`),
  UNIQUE KEY `email` (`email`)
) ENGINE=MyISAM AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `users`
--

INSERT INTO `users` (`id`, `username`, `email`, `password_hash`, `pixel_pattern`, `bio`, `avatar`, `created_at`) VALUES
(1, 'admin', 'admin@socialsecure.com', 'scrypt:32768:8:1$PfCTUnaULofcph7q$e7dfa8a3fe6afb2223ab88f46e6f34358be183d0cf250786302170e67e2bbc9f69e965c2b5a61c08742f5ef1857d4e7994e4785b3d19118a6c3b55ce2d9a0a64', '1,5,9', NULL, NULL, '2026-04-20 15:13:37'),
(2, 'chandru@gamil.com', 'chandru@gmail.com', 'scrypt:32768:8:1$3z6s6zOmlzpii7Qf$25dea9e31cf77f155e55732c18407948951c79f919b6538bfdab7b214c55cb5e7667faccdfb9a32b7ad63c4d88bed73e9a4c098c20d1af4c0185e5cf10cfffd4', '3,5,6,8', NULL, NULL, '2026-04-20 15:19:01'),
(3, 'alice', 'alice@test.com', 'scrypt:32768:8:1$fJPq126ooc2PNVP8$064dd6dd1c97e37344fc8b33b7432f4cf7e14874efc8aec1ca034fb7e6cb6b59119ee2bb29dfde09a627eae7d7f743174e77630a609b14fc99e0e8b11bbe18b6', '1,2,3', NULL, NULL, '2026-04-20 15:29:22'),
(4, 'bob', 'bob@test.com', 'scrypt:32768:8:1$pbeQLjpq2sQ1fBqh$969df6b09f0e0cfcb98c94b5524a248d4a74ce85b33e360d247d2f0d703a6ecc28964e1a5e14fe45a8043f13bd89213d7169c6843b5fc3942b30670acaddbf67', '1,2,3', NULL, NULL, '2026-04-20 15:29:22'),
(5, 'charlie', 'charlie@test.com', 'scrypt:32768:8:1$Syp0BpkuEISopy2Y$c726b440998971dfeb4d330bfa9107720119690bd2d6fd9dec3029fa2e94182c41747b22d6e193856964f8209e6e02c6937c9c0afd603c18b194e372abedf5e9', '1,2,3', NULL, NULL, '2026-04-20 15:29:22'),
(6, 'david', 'david@test.com', 'scrypt:32768:8:1$aKZysMNiqgKkuaGv$793eb0d31d0df49a805322017eabf3605f6822bbf1054fe4ffd98673ea1dd09510eb316f1cc5ca67cec06fd7ab2f7d9860f96a8251f33f020868fc0874e55879', '1,2,3', NULL, NULL, '2026-04-20 15:29:22'),
(7, 'eve', 'eve@test.com', 'scrypt:32768:8:1$7dtg4ES0KMGTWJw2$0708a1c7b949ea6c27070e65be2f93d1687384fe764bfbe92d291835990d75fdbf4145955282e3ac944825290cd1aa36a8365b5d859765fced6a408c4f8dff89', '1,2,3', NULL, NULL, '2026-04-20 15:29:22'),
(8, 'fiona', 'fiona@test.com', 'scrypt:32768:8:1$k9lC7myO0fMGqQ8B$b1a9451dab88a98e301f1b0b91358b907e69daac2e3a9e832f84de280989837d58220232c265d68e9fbfffa1ce4ed62217ed67c9145dcabd850c0a212eed885d', '1,2,3', NULL, NULL, '2026-04-20 15:38:11'),
(9, 'george', 'george@test.com', 'scrypt:32768:8:1$wrF7hGVTq2NuNswZ$9121f93980e6d8e0003e28669c94d116313780fc8dc7a89ffbb41bd25a213dad4bfb886c4f634b7c086ad61dcc7eceea06528cdd0db1968f07d7e5a1efc83800', '1,2,3', NULL, NULL, '2026-04-20 15:38:11'),
(10, 'hannah', 'hannah@test.com', 'scrypt:32768:8:1$2N3JU20dQlw7L2VC$6e9e6d8330ebdc6cbbc56bb07c48d327ff2f0ff8d7dd77399c79816aaef945ba1026e69f3bd13ea9040ed2bdaaf378fb746a21f18e0106d112cf79d66679009c', '1,2,3', NULL, NULL, '2026-04-20 15:38:11'),
(11, 'ian', 'ian@test.com', 'scrypt:32768:8:1$vOxCADayduv4a9Ka$515374b7367701f603642e6936ffd75cee5a95808d1d8431de573592a1b9228717444fe2db4a1670f5781561b4f4de2c236bcfff70126e17b39d250f1f5ea660', '1,2,3', NULL, NULL, '2026-04-20 15:38:11'),
(12, 'jane', 'jane@test.com', 'scrypt:32768:8:1$PK6jgkypO45rM5R4$eda6f3a7d243de3b6946c6fb1fd01767385dc6a382badff464a1e9d1a9d2bb6b80b5c062312209c8b0c69e6ae96dd62948163bb125107a39c790e66da8f6b00c', '1,2,3', NULL, NULL, '2026-04-20 15:38:12');
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
