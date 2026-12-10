CREATE TABLE students (
    id SERIAL PRIMARY KEY,
    student_name VARCHAR(100),
    roll_number INT,
    class_name VARCHAR(50),
    department VARCHAR(50),
    year INT,
    email VARCHAR(100) UNIQUE,
    password VARCHAR(100)
);

CREATE TABLE teachers (
    id SERIAL PRIMARY KEY,
    teacher_name VARCHAR(100),
    department VARCHAR(50),
    subject VARCHAR(50),
    email VARCHAR(100) UNIQUE,
    password VARCHAR(100)
);

CREATE TABLE admins (
    id SERIAL PRIMARY KEY,
    admin_name VARCHAR(100),
    email VARCHAR(100) UNIQUE,
    password VARCHAR(100)
);

CREATE TABLE pending_students (
    id SERIAL PRIMARY KEY,
    student_name VARCHAR(100),
    roll_number INT,
    class_name VARCHAR(50),
    department VARCHAR(50),
    year INT,
    email VARCHAR(100) UNIQUE,
    password VARCHAR(100)
);