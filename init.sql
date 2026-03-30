-- init.sql – runs once when the postgres container first starts
CREATE DATABASE sales_db;
CREATE USER sales_user WITH PASSWORD 'sales_pass';
GRANT ALL PRIVILEGES ON DATABASE sales_db TO sales_user;

\connect sales_db
GRANT ALL ON SCHEMA public TO sales_user;
