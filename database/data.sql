-- data.sql : generated deterministically from schema.sql (no LLM)
-- Generated at 2026-12-03T14:52:37
-- Tables: 32 | from schema.sql: 0 | from MS Access: 32 (542 rows) | empty: 0 | missing data: 0 | synthetic: 0
BEGIN;

SET search_path TO fe_rv;

-- fe_rv.tblorganizations_eoc: 5 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblorganizations_eoc (organization_id, organization_name, industry, website, parent_organization_id, is_active, created_date) VALUES
    (1, 'TechNova Solutions', 'Software', 'https://technova.example', NULL, TRUE, '2010-03-01 00:00:00+00:00'),
    (2, 'TechNova International', 'Software', 'https://intl.technova.example', 1, TRUE, '2015-06-15 00:00:00+00:00'),
    (3, 'Meridian Health Group', 'Healthcare', 'https://meridian.example', NULL, TRUE, '2008-01-10 00:00:00+00:00'),
    (4, 'Apex Financial', 'Finance', 'https://apexfin.example', NULL, TRUE, '2012-09-01 00:00:00+00:00'),
    (5, 'GreenField Logistics', 'Transport', 'https://greenfield.example', NULL, TRUE, '2018-02-20 00:00:00+00:00');
SELECT setval(pg_get_serial_sequence('fe_rv.tblorganizations_eoc', 'organization_id'), COALESCE((SELECT MAX(organization_id) FROM fe_rv.tblorganizations_eoc), 0) + 1, false);

-- fe_rv.tbldepartments_eoc: 11 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tbldepartments_eoc (department_id, organization_id, department_name, department_head, budget, is_active) VALUES
    (1, 1, 'Engineering', 24, 2500000.0, TRUE),
    (2, 1, 'Human Resources', 2, 450000.0, TRUE),
    (3, 1, 'Sales', 4, 1200000.0, TRUE),
    (4, 1, 'IT Support', 9, 600000.0, TRUE),
    (5, 3, 'Nursing Operations', 14, 1800000.0, TRUE),
    (6, 3, 'Administration', 20, 500000.0, TRUE),
    (7, 4, 'Advisory', 7, 900000.0, TRUE),
    (8, 4, 'Compliance', 16, 400000.0, TRUE),
    (9, 5, 'Fleet Operations', 12, 1500000.0, TRUE),
    (10, 5, 'Customer Care', 19, 350000.0, TRUE),
    (11, 2, 'Regional Sales', 15, 700000.0, TRUE);
SELECT setval(pg_get_serial_sequence('fe_rv.tbldepartments_eoc', 'department_id'), COALESCE((SELECT MAX(department_id) FROM fe_rv.tbldepartments_eoc), 0) + 1, false);

-- fe_rv.tblpositions_eoc: 10 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblpositions_eoc (position_id, department_id, position_title, min_salary, max_salary, is_active) VALUES
    (1, 1, 'Software Engineer', 70000.0, 110000.0, TRUE),
    (2, 1, 'Senior Software Engineer', 110000.0, 150000.0, TRUE),
    (3, 1, 'QA Analyst', 60000.0, 90000.0, TRUE),
    (4, 2, 'HR Manager', 75000.0, 105000.0, TRUE),
    (5, 3, 'Account Executive', 60000.0, 120000.0, TRUE),
    (6, 9, 'Operations Analyst', 55000.0, 85000.0, TRUE),
    (7, 7, 'Financial Analyst', 65000.0, 95000.0, TRUE),
    (8, 1, 'Project Manager', 90000.0, 130000.0, TRUE),
    (9, 4, 'Support Specialist', 45000.0, 65000.0, TRUE),
    (10, 1, 'Engineering Director', 150000.0, 210000.0, TRUE);
SELECT setval(pg_get_serial_sequence('fe_rv.tblpositions_eoc', 'position_id'), COALESCE((SELECT MAX(position_id) FROM fe_rv.tblpositions_eoc), 0) + 1, false);

-- fe_rv.tblpeople_eoc: 24 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblpeople_eoc (person_id, first_name, last_name, middle_name, preferred_name, date_of_birth, gender, national_id, marital_status, photo_path, job_title, hire_date, is_active, organization_id, department_id, position_id, manager_id, notes, created_date, modified_date) VALUES
    (1, 'James', 'Smith', NULL, NULL, '1968-01-01 00:00:00+00:00', 'Male', 'NID-100000', 'Married', NULL, 'Software Engineer', '2016-01-01 00:00:00+00:00', TRUE, 1, 1, 1, NULL, 'Joined as Software Engineer. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (2, 'Maria', 'Johnson', NULL, NULL, '1969-02-02 00:00:00+00:00', 'Female', 'NID-100037', 'Single', NULL, 'Senior Software Engineer', '2017-02-02 00:00:00+00:00', TRUE, 2, 11, 2, NULL, 'Joined as Senior Software Engineer. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (3, 'David', 'Williams', NULL, NULL, '1970-03-03 00:00:00+00:00', 'Male', 'NID-100074', 'Married', NULL, 'QA Analyst', '2018-03-03 00:00:00+00:00', TRUE, 3, 5, 3, NULL, 'Joined as QA Analyst. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (4, 'Sarah', 'Brown', NULL, NULL, '1971-04-04 00:00:00+00:00', 'Female', 'NID-100111', 'Divorced', NULL, 'HR Manager', '2019-04-04 00:00:00+00:00', TRUE, 4, 8, 4, NULL, 'Joined as HR Manager. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (5, 'Michael', 'Jones', NULL, NULL, '1972-05-05 00:00:00+00:00', 'Male', 'NID-100148', 'Married', NULL, 'Account Executive', '2020-05-05 00:00:00+00:00', TRUE, 5, 9, 5, 1, 'Joined as Account Executive. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (6, 'Emily', 'Garcia', NULL, NULL, '1973-06-06 00:00:00+00:00', 'Female', 'NID-100185', 'Single', NULL, 'Operations Analyst', '2021-06-06 00:00:00+00:00', TRUE, 1, 2, 6, 2, 'Joined as Operations Analyst. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (7, 'Robert', 'Miller', NULL, NULL, '1974-07-07 00:00:00+00:00', 'Male', 'NID-100222', 'Married', NULL, 'Financial Analyst', '2022-07-07 00:00:00+00:00', TRUE, 2, 11, 7, 3, 'Joined as Financial Analyst. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (8, 'Jennifer', 'Davis', NULL, NULL, '1975-08-08 00:00:00+00:00', 'Female', 'NID-100259', 'Divorced', NULL, 'Project Manager', '2023-08-08 00:00:00+00:00', FALSE, 3, 6, 8, 4, 'Joined as Project Manager. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (9, 'William', 'Rodriguez', NULL, NULL, '1976-09-09 00:00:00+00:00', 'Male', 'NID-100296', 'Married', NULL, 'Support Specialist', '2024-09-09 00:00:00+00:00', TRUE, 4, 7, 9, 1, 'Joined as Support Specialist. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (10, 'Linda', 'Martinez', NULL, NULL, '1977-10-10 00:00:00+00:00', 'Female', 'NID-100333', 'Single', NULL, 'Engineering Director', '2025-10-10 00:00:00+00:00', TRUE, 5, 10, 10, 2, 'Joined as Engineering Director. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (11, 'Richard', 'Anderson', NULL, NULL, '1978-11-11 00:00:00+00:00', 'Male', 'NID-100370', 'Married', NULL, 'Software Engineer', '2016-11-11 00:00:00+00:00', TRUE, 1, 3, 1, 3, 'Joined as Software Engineer. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (12, 'Patricia', 'Taylor', NULL, NULL, '1979-12-12 00:00:00+00:00', 'Female', 'NID-100407', 'Divorced', NULL, 'Senior Software Engineer', '2017-12-12 00:00:00+00:00', TRUE, 2, 11, 2, 4, 'Joined as Senior Software Engineer. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (13, 'Thomas', 'Thomas', NULL, NULL, '1980-01-13 00:00:00+00:00', 'Male', 'NID-100444', 'Married', NULL, 'QA Analyst', '2018-01-13 00:00:00+00:00', TRUE, 3, 5, 3, 1, 'Joined as QA Analyst. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (14, 'Elizabeth', 'Moore', NULL, NULL, '1981-02-14 00:00:00+00:00', 'Female', 'NID-100481', 'Single', NULL, 'HR Manager', '2019-02-14 00:00:00+00:00', TRUE, 4, 8, 4, 2, 'Joined as HR Manager. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (15, 'Charles', 'Jackson', NULL, NULL, '1982-03-15 00:00:00+00:00', 'Male', 'NID-100518', 'Married', NULL, 'Account Executive', '2020-03-15 00:00:00+00:00', TRUE, 5, 9, 5, 3, 'Joined as Account Executive. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (16, 'Susan', 'Martin', NULL, NULL, '1983-04-16 00:00:00+00:00', 'Female', 'NID-100555', 'Divorced', NULL, 'Operations Analyst', '2021-04-16 00:00:00+00:00', FALSE, 1, 4, 6, 4, 'Joined as Operations Analyst. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (17, 'Christopher', 'Lee', NULL, NULL, '1984-05-17 00:00:00+00:00', 'Male', 'NID-100592', 'Married', NULL, 'Financial Analyst', '2022-05-17 00:00:00+00:00', TRUE, 2, 11, 7, 1, 'Joined as Financial Analyst. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (18, 'Ashley', 'Thompson', NULL, NULL, '1985-06-18 00:00:00+00:00', 'Female', 'NID-100629', 'Single', NULL, 'Project Manager', '2023-06-18 00:00:00+00:00', TRUE, 3, 6, 8, 2, 'Joined as Project Manager. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (19, 'Daniel', 'White', NULL, NULL, '1986-07-19 00:00:00+00:00', 'Male', 'NID-100666', 'Married', NULL, 'Support Specialist', '2024-07-19 00:00:00+00:00', TRUE, 4, 7, 9, 3, 'Joined as Support Specialist. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (20, 'Amanda', 'Harris', NULL, NULL, '1987-08-20 00:00:00+00:00', 'Female', 'NID-100703', 'Divorced', NULL, 'Engineering Director', '2025-08-20 00:00:00+00:00', TRUE, 5, 10, 10, 4, 'Joined as Engineering Director. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (21, 'Matthew', 'Clark', NULL, NULL, '1988-09-21 00:00:00+00:00', 'Male', 'NID-100740', 'Married', NULL, 'Software Engineer', '2016-09-21 00:00:00+00:00', TRUE, 1, 1, 1, 1, 'Joined as Software Engineer. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (22, 'Nancy', 'Lewis', NULL, NULL, '1989-10-22 00:00:00+00:00', 'Female', 'NID-100777', 'Single', NULL, 'Senior Software Engineer', '2017-10-22 00:00:00+00:00', FALSE, 2, 11, 2, 2, 'Joined as Senior Software Engineer. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (23, 'Anthony', 'Walker', NULL, NULL, '1990-11-23 00:00:00+00:00', 'Male', 'NID-100814', 'Married', NULL, 'QA Analyst', '2018-11-23 00:00:00+00:00', TRUE, 3, 5, 3, 3, 'Joined as QA Analyst. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00'),
    (24, 'Karen', 'Hall', NULL, NULL, '1991-12-24 00:00:00+00:00', 'Female', 'NID-100851', 'Divorced', NULL, 'HR Manager', '2019-12-24 00:00:00+00:00', TRUE, 4, 8, 4, 4, 'Joined as HR Manager. Profile created during initial data import.', '2025-01-15 00:00:00+00:00', '2025-01-15 00:00:00+00:00');
SELECT setval(pg_get_serial_sequence('fe_rv.tblpeople_eoc', 'person_id'), COALESCE((SELECT MAX(person_id) FROM fe_rv.tblpeople_eoc), 0) + 1, false);

-- fe_rv.tbladdresstypes_eoc: 4 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tbladdresstypes_eoc (address_type_id, type_name) VALUES
    (1, 'Home'),
    (2, 'Work'),
    (3, 'Mailing'),
    (4, 'Billing');
SELECT setval(pg_get_serial_sequence('fe_rv.tbladdresstypes_eoc', 'address_type_id'), COALESCE((SELECT MAX(address_type_id) FROM fe_rv.tbladdresstypes_eoc), 0) + 1, false);

-- fe_rv.tblcountries_eoc: 6 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblcountries_eoc (country_id, country_name, country_code, is_active) VALUES
    (1, 'United States', 'US', TRUE),
    (2, 'United Kingdom', 'GB', TRUE),
    (3, 'Canada', 'CA', TRUE),
    (4, 'Germany', 'DE', TRUE),
    (5, 'India', 'IN', TRUE),
    (6, 'Australia', 'AU', TRUE);
SELECT setval(pg_get_serial_sequence('fe_rv.tblcountries_eoc', 'country_id'), COALESCE((SELECT MAX(country_id) FROM fe_rv.tblcountries_eoc), 0) + 1, false);

-- fe_rv.tblstates_eoc: 9 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblstates_eoc (state_id, country_id, state_name, state_code) VALUES
    (1, 1, 'California', 'CA'),
    (2, 1, 'New York', 'NY'),
    (3, 1, 'Texas', 'TX'),
    (4, 1, 'Washington', 'WA'),
    (5, 2, 'England', 'ENG'),
    (6, 3, 'Ontario', 'ON'),
    (7, 4, 'Bavaria', 'BY'),
    (8, 5, 'Karnataka', 'KA'),
    (9, 6, 'New South Wales', 'NSW');
SELECT setval(pg_get_serial_sequence('fe_rv.tblstates_eoc', 'state_id'), COALESCE((SELECT MAX(state_id) FROM fe_rv.tblstates_eoc), 0) + 1, false);

-- fe_rv.tblcities_eoc: 12 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblcities_eoc (city_id, state_id, city_name) VALUES
    (1, 1, 'Los Angeles'),
    (2, 1, 'San Francisco'),
    (3, 2, 'New York'),
    (4, 2, 'Buffalo'),
    (5, 3, 'Austin'),
    (6, 3, 'Dallas'),
    (7, 4, 'Seattle'),
    (8, 5, 'London'),
    (9, 6, 'Toronto'),
    (10, 7, 'Munich'),
    (11, 8, 'Bangalore'),
    (12, 9, 'Sydney');
SELECT setval(pg_get_serial_sequence('fe_rv.tblcities_eoc', 'city_id'), COALESCE((SELECT MAX(city_id) FROM fe_rv.tblcities_eoc), 0) + 1, false);

-- fe_rv.tbladdresses_eoc: 36 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tbladdresses_eoc (address_id, person_id, address_type_id, address_line1, address_line2, city_id, state_id, country_id, postal_code, is_primary) VALUES
    (1, 1, 1, '700 Maple St', NULL, 1, 1, 1, '10000', TRUE),
    (2, 1, 2, '500 Business Pkwy, Suite 200', NULL, 1, 1, 1, '910', FALSE),
    (3, 2, 1, '707 Oak Ave', NULL, 2, 1, 1, '10111', TRUE),
    (4, 3, 1, '714 Cedar Ln', NULL, 3, 2, 1, '10222', TRUE),
    (5, 3, 2, '500 Business Pkwy, Suite 200', NULL, 2, 1, 1, '912', FALSE),
    (6, 4, 1, '721 Pine Rd', NULL, 4, 2, 1, '10333', TRUE),
    (7, 5, 1, '728 Elm Dr', NULL, 5, 3, 1, '10444', TRUE),
    (8, 5, 2, '500 Business Pkwy, Suite 200', NULL, 5, 3, 1, '914', FALSE),
    (9, 6, 1, '735 Maple St', NULL, 6, 3, 1, '10555', TRUE),
    (10, 7, 1, '742 Oak Ave', NULL, 7, 4, 1, '10666', TRUE),
    (11, 7, 2, '500 Business Pkwy, Suite 200', NULL, 3, 2, 1, '916', FALSE),
    (12, 8, 1, '749 Cedar Ln', NULL, 8, 5, 2, '10777', TRUE),
    (13, 9, 1, '756 Pine Rd', NULL, 9, 6, 3, '10888', TRUE),
    (14, 9, 2, '500 Business Pkwy, Suite 200', NULL, 3, 2, 1, '918', FALSE),
    (15, 10, 1, '763 Elm Dr', NULL, 10, 7, 4, '10999', TRUE),
    (16, 11, 1, '770 Maple St', NULL, 11, 8, 5, '11110', TRUE),
    (17, 11, 2, '500 Business Pkwy, Suite 200', NULL, 1, 1, 1, '920', FALSE),
    (18, 12, 1, '777 Oak Ave', NULL, 12, 9, 6, '11221', TRUE),
    (19, 13, 1, '784 Cedar Ln', NULL, 1, 1, 1, '11332', TRUE),
    (20, 13, 2, '500 Business Pkwy, Suite 200', NULL, 2, 1, 1, '922', FALSE),
    (21, 14, 1, '791 Pine Rd', NULL, 2, 1, 1, '11443', TRUE),
    (22, 15, 1, '798 Elm Dr', NULL, 3, 2, 1, '11554', TRUE),
    (23, 15, 2, '500 Business Pkwy, Suite 200', NULL, 5, 3, 1, '924', FALSE),
    (24, 16, 1, '805 Maple St', NULL, 4, 2, 1, '11665', TRUE),
    (25, 17, 1, '812 Oak Ave', NULL, 5, 3, 1, '11776', TRUE),
    (26, 17, 2, '500 Business Pkwy, Suite 200', NULL, 3, 2, 1, '926', FALSE),
    (27, 18, 1, '819 Cedar Ln', NULL, 6, 3, 1, '11887', TRUE),
    (28, 19, 1, '826 Pine Rd', NULL, 7, 4, 1, '11998', TRUE),
    (29, 19, 2, '500 Business Pkwy, Suite 200', NULL, 3, 2, 1, '928', FALSE),
    (30, 20, 1, '833 Elm Dr', NULL, 8, 5, 2, '12109', TRUE),
    (31, 21, 1, '840 Maple St', NULL, 9, 6, 3, '12220', TRUE),
    (32, 21, 2, '500 Business Pkwy, Suite 200', NULL, 1, 1, 1, '930', FALSE),
    (33, 22, 1, '847 Oak Ave', NULL, 10, 7, 4, '12331', TRUE),
    (34, 23, 1, '854 Cedar Ln', NULL, 11, 8, 5, '12442', TRUE),
    (35, 23, 2, '500 Business Pkwy, Suite 200', NULL, 2, 1, 1, '932', FALSE),
    (36, 24, 1, '861 Pine Rd', NULL, 12, 9, 6, '12553', TRUE);
SELECT setval(pg_get_serial_sequence('fe_rv.tbladdresses_eoc', 'address_id'), COALESCE((SELECT MAX(address_id) FROM fe_rv.tbladdresses_eoc), 0) + 1, false);

-- fe_rv.tblappointments_eoc: 10 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblappointments_eoc (appointment_id, person_id, title, location, start_date_time, end_date_time, notes) VALUES
    (1, 1, 'Onboarding Session', 'Conference Room 1', '2026-09-03 21:25:00+00:00', '2026-09-03 22:25:00+00:00', 'Auto-generated sample appointment'),
    (2, 3, 'Performance Review', 'Conference Room 2', '2026-09-04 22:25:00+00:00', '2026-09-04 23:25:00+00:00', 'Auto-generated sample appointment'),
    (3, 5, 'Team Standup', 'Conference Room 3', '2026-09-05 23:25:00+00:00', '2026-09-06 00:25:00+00:00', 'Auto-generated sample appointment'),
    (4, 7, 'Client Meeting', 'Conference Room 1', '2026-09-07 00:25:00+00:00', '2026-09-07 01:25:00+00:00', 'Auto-generated sample appointment'),
    (5, 9, 'Training Workshop', 'Conference Room 2', '2026-09-08 01:25:00+00:00', '2026-09-08 02:25:00+00:00', 'Auto-generated sample appointment'),
    (6, 11, 'Exit Interview', 'Conference Room 3', '2026-09-09 02:25:00+00:00', '2026-09-09 03:25:00+00:00', 'Auto-generated sample appointment'),
    (7, 13, 'Lunch and Learn', 'Conference Room 1', '2026-09-09 21:25:00+00:00', '2026-09-09 22:25:00+00:00', 'Auto-generated sample appointment'),
    (8, 15, 'Project Kickoff', 'Conference Room 2', '2026-09-10 22:25:00+00:00', '2026-09-10 23:25:00+00:00', 'Auto-generated sample appointment'),
    (9, 17, 'Annual Health Check', 'Conference Room 3', '2026-09-11 23:25:00+00:00', '2026-09-12 00:25:00+00:00', 'Auto-generated sample appointment'),
    (10, 19, 'Quarterly Planning', 'Conference Room 1', '2026-09-13 00:25:00+00:00', '2026-09-13 01:25:00+00:00', 'Auto-generated sample appointment');
SELECT setval(pg_get_serial_sequence('fe_rv.tblappointments_eoc', 'appointment_id'), COALESCE((SELECT MAX(appointment_id) FROM fe_rv.tblappointments_eoc), 0) + 1, false);

-- fe_rv.tblusers_eoc: 3 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblusers_eoc (user_id, user_name, full_name, email_address, role, is_active) VALUES
    (1, 'admin', 'Alex Morgan', 'alex.morgan@example.com', 'Administrator', TRUE),
    (2, 'jchen', 'Jordan Chen', 'jordan.chen@example.com', 'Manager', TRUE),
    (3, 'ppatel', 'Priya Patel', 'priya.patel@example.com', 'Data Entry', TRUE);
SELECT setval(pg_get_serial_sequence('fe_rv.tblusers_eoc', 'user_id'), COALESCE((SELECT MAX(user_id) FROM fe_rv.tblusers_eoc), 0) + 1, false);

-- fe_rv.tblauditlog_eoc: 12 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblauditlog_eoc (audit_id, table_name, record_id, action, changed_by, change_date, old_value, new_value) VALUES
    (1, 'tblPeople', 1, 'INSERT', 1, '2026-09-07 00:00:00+00:00', NULL, 'Sample audit entry 0'),
    (2, 'tblTasks', 2, 'UPDATE', 1, '2026-09-06 00:00:00+00:00', NULL, 'Sample audit entry 1'),
    (3, 'tblNotes', 3, 'UPDATE', 1, '2026-09-05 00:00:00+00:00', NULL, 'Sample audit entry 2'),
    (4, 'tblAddresses', 4, 'INSERT', 1, '2026-09-04 00:00:00+00:00', NULL, 'Sample audit entry 3'),
    (5, 'tblPeople', 5, 'UPDATE', 1, '2026-09-03 00:00:00+00:00', NULL, 'Sample audit entry 4'),
    (6, 'tblTasks', 6, 'UPDATE', 1, '2026-09-02 00:00:00+00:00', NULL, 'Sample audit entry 5'),
    (7, 'tblNotes', 7, 'INSERT', 1, '2026-09-01 00:00:00+00:00', NULL, 'Sample audit entry 6'),
    (8, 'tblAddresses', 8, 'UPDATE', 1, '2026-08-31 00:00:00+00:00', NULL, 'Sample audit entry 7'),
    (9, 'tblPeople', 9, 'UPDATE', 1, '2026-08-30 00:00:00+00:00', NULL, 'Sample audit entry 8'),
    (10, 'tblTasks', 10, 'INSERT', 1, '2026-08-29 00:00:00+00:00', NULL, 'Sample audit entry 9'),
    (11, 'tblNotes', 11, 'UPDATE', 1, '2026-08-28 00:00:00+00:00', NULL, 'Sample audit entry 10'),
    (12, 'tblAddresses', 12, 'UPDATE', 1, '2026-08-27 00:00:00+00:00', NULL, 'Sample audit entry 11');
SELECT setval(pg_get_serial_sequence('fe_rv.tblauditlog_eoc', 'audit_id'), COALESCE((SELECT MAX(audit_id) FROM fe_rv.tblauditlog_eoc), 0) + 1, false);

-- fe_rv.tbldocuments_eoc: 14 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tbldocuments_eoc (document_id, person_id, document_name, category, file_path, upload_date, expiry_date) VALUES
    (1, 1, 'Contract - person 1', 'Contract', '\files\person1\Contract.pdf', '2026-09-07 00:00:00+00:00', '2027-03-06 00:00:00+00:00'),
    (2, 3, 'Resume - person 3', 'Resume', '\files\person3\Resume.pdf', '2026-09-02 00:00:00+00:00', NULL),
    (3, 5, 'Certificate - person 5', 'Certificate', '\files\person5\Certificate.pdf', '2026-08-28 00:00:00+00:00', NULL),
    (4, 7, 'ID Copy - person 7', 'ID Copy', '\files\person7\ID Copy.pdf', '2026-08-23 00:00:00+00:00', NULL),
    (5, 9, 'Contract - person 9', 'Contract', '\files\person9\Contract.pdf', '2026-08-18 00:00:00+00:00', '2027-04-15 00:00:00+00:00'),
    (6, 11, 'Resume - person 11', 'Resume', '\files\person11\Resume.pdf', '2026-08-13 00:00:00+00:00', NULL),
    (7, 13, 'Certificate - person 13', 'Certificate', '\files\person13\Certificate.pdf', '2026-08-08 00:00:00+00:00', NULL),
    (8, 15, 'ID Copy - person 15', 'ID Copy', '\files\person15\ID Copy.pdf', '2026-08-03 00:00:00+00:00', NULL),
    (9, 17, 'Contract - person 17', 'Contract', '\files\person17\Contract.pdf', '2026-07-29 00:00:00+00:00', '2027-05-25 00:00:00+00:00'),
    (10, 19, 'Resume - person 19', 'Resume', '\files\person19\Resume.pdf', '2026-07-24 00:00:00+00:00', NULL),
    (11, 21, 'Certificate - person 21', 'Certificate', '\files\person21\Certificate.pdf', '2026-07-19 00:00:00+00:00', NULL),
    (12, 23, 'ID Copy - person 23', 'ID Copy', '\files\person23\ID Copy.pdf', '2026-07-14 00:00:00+00:00', NULL),
    (13, 1, 'Contract - person 1', 'Contract', '\files\person1\Contract.pdf', '2026-07-09 00:00:00+00:00', '2027-07-04 00:00:00+00:00'),
    (14, 3, 'Resume - person 3', 'Resume', '\files\person3\Resume.pdf', '2026-07-04 00:00:00+00:00', NULL);
SELECT setval(pg_get_serial_sequence('fe_rv.tbldocuments_eoc', 'document_id'), COALESCE((SELECT MAX(document_id) FROM fe_rv.tbldocuments_eoc), 0) + 1, false);

-- fe_rv.tblemailtypes_eoc: 3 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblemailtypes_eoc (email_type_id, type_name) VALUES
    (1, 'Personal'),
    (2, 'Work'),
    (3, 'Other');
SELECT setval(pg_get_serial_sequence('fe_rv.tblemailtypes_eoc', 'email_type_id'), COALESCE((SELECT MAX(email_type_id) FROM fe_rv.tblemailtypes_eoc), 0) + 1, false);

-- fe_rv.tblemails_eoc: 48 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblemails_eoc (email_id, person_id, email_type_id, email_address, is_primary) VALUES
    (1, 1, 1, 'james.smith@example.com', FALSE),
    (2, 1, 2, 'james.smith@technova.example', TRUE),
    (3, 2, 1, 'maria.johnson@example.com', FALSE),
    (4, 2, 2, 'maria.johnson@technova.example', TRUE),
    (5, 3, 1, 'david.williams@example.com', FALSE),
    (6, 3, 2, 'david.williams@technova.example', TRUE),
    (7, 4, 1, 'sarah.brown@example.com', FALSE),
    (8, 4, 2, 'sarah.brown@technova.example', TRUE),
    (9, 5, 1, 'michael.jones@example.com', FALSE),
    (10, 5, 2, 'michael.jones@technova.example', TRUE),
    (11, 6, 1, 'emily.garcia@example.com', FALSE),
    (12, 6, 2, 'emily.garcia@technova.example', TRUE),
    (13, 7, 1, 'robert.miller@example.com', FALSE),
    (14, 7, 2, 'robert.miller@technova.example', TRUE),
    (15, 8, 1, 'jennifer.davis@example.com', FALSE),
    (16, 8, 2, 'jennifer.davis@technova.example', TRUE),
    (17, 9, 1, 'william.rodriguez@example.com', FALSE),
    (18, 9, 2, 'william.rodriguez@technova.example', TRUE),
    (19, 10, 1, 'linda.martinez@example.com', FALSE),
    (20, 10, 2, 'linda.martinez@technova.example', TRUE),
    (21, 11, 1, 'richard.anderson@example.com', FALSE),
    (22, 11, 2, 'richard.anderson@technova.example', TRUE),
    (23, 12, 1, 'patricia.taylor@example.com', FALSE),
    (24, 12, 2, 'patricia.taylor@technova.example', TRUE),
    (25, 13, 1, 'thomas.thomas@example.com', FALSE),
    (26, 13, 2, 'thomas.thomas@technova.example', TRUE),
    (27, 14, 1, 'elizabeth.moore@example.com', FALSE),
    (28, 14, 2, 'elizabeth.moore@technova.example', TRUE),
    (29, 15, 1, 'charles.jackson@example.com', FALSE),
    (30, 15, 2, 'charles.jackson@technova.example', TRUE),
    (31, 16, 1, 'susan.martin@example.com', FALSE),
    (32, 16, 2, 'susan.martin@technova.example', TRUE),
    (33, 17, 1, 'christopher.lee@example.com', FALSE),
    (34, 17, 2, 'christopher.lee@technova.example', TRUE),
    (35, 18, 1, 'ashley.thompson@example.com', FALSE),
    (36, 18, 2, 'ashley.thompson@technova.example', TRUE),
    (37, 19, 1, 'daniel.white@example.com', FALSE),
    (38, 19, 2, 'daniel.white@technova.example', TRUE),
    (39, 20, 1, 'amanda.harris@example.com', FALSE),
    (40, 20, 2, 'amanda.harris@technova.example', TRUE),
    (41, 21, 1, 'matthew.clark@example.com', FALSE),
    (42, 21, 2, 'matthew.clark@technova.example', TRUE),
    (43, 22, 1, 'nancy.lewis@example.com', FALSE),
    (44, 22, 2, 'nancy.lewis@technova.example', TRUE),
    (45, 23, 1, 'anthony.walker@example.com', FALSE),
    (46, 23, 2, 'anthony.walker@technova.example', TRUE),
    (47, 24, 1, 'karen.hall@example.com', FALSE),
    (48, 24, 2, 'karen.hall@technova.example', TRUE);
SELECT setval(pg_get_serial_sequence('fe_rv.tblemails_eoc', 'email_id'), COALESCE((SELECT MAX(email_id) FROM fe_rv.tblemails_eoc), 0) + 1, false);

-- fe_rv.tblemergencycontacts_eoc: 15 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblemergencycontacts_eoc (emergency_contact_id, person_id, contact_name, relationship, phone_number, email_address) VALUES
    (1, 1, 'Michael Miller', 'Spouse', '+1-555-7700', 'contact0@example.com'),
    (2, 3, 'Emily Davis', 'Parent', '+1-555-7701', 'contact1@example.com'),
    (3, 5, 'Robert Rodriguez', 'Sibling', '+1-555-7702', 'contact2@example.com'),
    (4, 7, 'Jennifer Martinez', 'Friend', '+1-555-7703', 'contact3@example.com'),
    (5, 9, 'William Anderson', 'Partner', '+1-555-7704', 'contact4@example.com'),
    (6, 11, 'Linda Taylor', 'Spouse', '+1-555-7705', 'contact5@example.com'),
    (7, 13, 'Richard Thomas', 'Parent', '+1-555-7706', 'contact6@example.com'),
    (8, 15, 'Patricia Moore', 'Sibling', '+1-555-7707', 'contact7@example.com'),
    (9, 17, 'Thomas Jackson', 'Friend', '+1-555-7708', 'contact8@example.com'),
    (10, 19, 'Elizabeth Martin', 'Partner', '+1-555-7709', 'contact9@example.com'),
    (11, 21, 'Charles Lee', 'Spouse', '+1-555-7710', 'contact10@example.com'),
    (12, 23, 'Susan Thompson', 'Parent', '+1-555-7711', 'contact11@example.com'),
    (13, 1, 'Christopher White', 'Sibling', '+1-555-7712', 'contact12@example.com'),
    (14, 3, 'Ashley Harris', 'Friend', '+1-555-7713', 'contact13@example.com'),
    (15, 5, 'Daniel Clark', 'Partner', '+1-555-7714', 'contact14@example.com');
SELECT setval(pg_get_serial_sequence('fe_rv.tblemergencycontacts_eoc', 'emergency_contact_id'), COALESCE((SELECT MAX(emergency_contact_id) FROM fe_rv.tblemergencycontacts_eoc), 0) + 1, false);

-- fe_rv.tblemploymenthistory_eoc: 31 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblemploymenthistory_eoc (employment_history_id, person_id, organization_id, department_id, position_id, start_date, end_date, employment_type, salary, termination_reason) VALUES
    (1, 1, 1, 1, 1, '2016-01-01 00:00:00+00:00', NULL, 'Full-Time', 55000.0, NULL),
    (2, 2, 2, 11, 2, '2017-01-01 00:00:00+00:00', NULL, 'Full-Time', 58700.0, NULL),
    (3, 3, 3, 5, 3, '2018-01-01 00:00:00+00:00', NULL, 'Full-Time', 62400.0, NULL),
    (4, 4, 4, 8, 4, '2019-01-01 00:00:00+00:00', NULL, 'Full-Time', 66100.0, NULL),
    (5, 5, 5, 9, 5, '2020-01-01 00:00:00+00:00', NULL, 'Full-Time', 69800.0, NULL),
    (6, 6, 1, 2, 6, '2021-01-01 00:00:00+00:00', NULL, 'Full-Time', 73500.0, NULL),
    (7, 7, 2, 11, 7, '2022-01-01 00:00:00+00:00', NULL, 'Full-Time', 77200.0, NULL),
    (8, 8, 3, 6, 8, '2023-01-01 00:00:00+00:00', NULL, 'Full-Time', 80900.0, NULL),
    (9, 9, 4, 7, 9, '2024-01-01 00:00:00+00:00', NULL, 'Full-Time', 84600.0, NULL),
    (10, 10, 5, 10, 10, '2025-01-01 00:00:00+00:00', NULL, 'Full-Time', 88300.0, NULL),
    (11, 11, 1, 3, 1, '2016-01-01 00:00:00+00:00', NULL, 'Full-Time', 92000.0, NULL),
    (12, 12, 2, 11, 2, '2017-01-01 00:00:00+00:00', NULL, 'Full-Time', 95700.0, NULL),
    (13, 13, 3, 5, 3, '2018-01-01 00:00:00+00:00', NULL, 'Full-Time', 99400.0, NULL),
    (14, 14, 4, 8, 4, '2019-01-01 00:00:00+00:00', NULL, 'Full-Time', 103100.0, NULL),
    (15, 15, 5, 9, 5, '2020-01-01 00:00:00+00:00', NULL, 'Full-Time', 106800.0, NULL),
    (16, 16, 1, 4, 6, '2021-01-01 00:00:00+00:00', NULL, 'Full-Time', 110500.0, NULL),
    (17, 17, 2, 11, 7, '2022-01-01 00:00:00+00:00', NULL, 'Full-Time', 114200.0, NULL),
    (18, 18, 3, 6, 8, '2023-01-01 00:00:00+00:00', NULL, 'Full-Time', 117900.0, NULL),
    (19, 19, 4, 7, 9, '2024-01-01 00:00:00+00:00', NULL, 'Full-Time', 121600.0, NULL),
    (20, 20, 5, 10, 10, '2025-01-01 00:00:00+00:00', NULL, 'Full-Time', 125300.0, NULL),
    (21, 21, 1, 1, 1, '2016-01-01 00:00:00+00:00', NULL, 'Full-Time', 129000.0, NULL),
    (22, 22, 2, 11, 2, '2017-01-01 00:00:00+00:00', NULL, 'Full-Time', 132700.0, NULL),
    (23, 23, 3, 5, 3, '2018-01-01 00:00:00+00:00', NULL, 'Full-Time', 136400.0, NULL),
    (24, 24, 4, 8, 4, '2019-01-01 00:00:00+00:00', NULL, 'Full-Time', 140100.0, NULL),
    (25, 2, 4, NULL, NULL, '2012-06-01 00:00:00+00:00', '2015-12-31 00:00:00+00:00', 'Full-Time', 52000.0, 'Career change'),
    (26, 4, 1, NULL, NULL, '2012-06-01 00:00:00+00:00', '2015-12-31 00:00:00+00:00', 'Full-Time', 52000.0, 'Career change'),
    (27, 6, 3, NULL, NULL, '2012-06-01 00:00:00+00:00', '2015-12-31 00:00:00+00:00', 'Full-Time', 52000.0, 'Career change'),
    (28, 10, 2, NULL, NULL, '2012-06-01 00:00:00+00:00', '2015-12-31 00:00:00+00:00', 'Full-Time', 52000.0, 'Career change'),
    (29, 13, 5, NULL, NULL, '2012-06-01 00:00:00+00:00', '2015-12-31 00:00:00+00:00', 'Full-Time', 52000.0, 'Career change'),
    (30, 17, 4, NULL, NULL, '2012-06-01 00:00:00+00:00', '2015-12-31 00:00:00+00:00', 'Full-Time', 52000.0, 'Career change'),
    (31, 20, 2, NULL, NULL, '2012-06-01 00:00:00+00:00', '2015-12-31 00:00:00+00:00', 'Full-Time', 52000.0, 'Career change');
SELECT setval(pg_get_serial_sequence('fe_rv.tblemploymenthistory_eoc', 'employment_history_id'), COALESCE((SELECT MAX(employment_history_id) FROM fe_rv.tblemploymenthistory_eoc), 0) + 1, false);

-- fe_rv.tblgroups_eoc: 4 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblgroups_eoc (group_id, group_name, description, is_active, created_date) VALUES
    (1, 'New Hires 2025', 'People who joined during 2025', TRUE, '2025-01-05 00:00:00+00:00'),
    (2, 'Leadership Circle', 'Managers and directors', TRUE, '2022-05-01 00:00:00+00:00'),
    (3, 'Volunteers', 'Community outreach volunteers', TRUE, '2023-03-15 00:00:00+00:00'),
    (4, 'Mentors', 'Mentoring program participants', TRUE, '2024-01-10 00:00:00+00:00');
SELECT setval(pg_get_serial_sequence('fe_rv.tblgroups_eoc', 'group_id'), COALESCE((SELECT MAX(group_id) FROM fe_rv.tblgroups_eoc), 0) + 1, false);

-- fe_rv.tblgroupmembers_eoc: 19 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblgroupmembers_eoc (group_member_id, group_id, person_id, joined_date, role) VALUES
    (1, 1, 5, '2025-02-01 00:00:00+00:00', 'Member'),
    (2, 1, 10, '2025-02-01 00:00:00+00:00', 'Member'),
    (3, 1, 15, '2025-02-01 00:00:00+00:00', 'Member'),
    (4, 1, 20, '2025-02-01 00:00:00+00:00', 'Member'),
    (5, 2, 4, '2025-02-01 00:00:00+00:00', 'Lead'),
    (6, 2, 9, '2025-02-01 00:00:00+00:00', 'Lead'),
    (7, 2, 14, '2025-02-01 00:00:00+00:00', 'Lead'),
    (8, 2, 19, '2025-02-01 00:00:00+00:00', 'Lead'),
    (9, 2, 24, '2025-02-01 00:00:00+00:00', 'Lead'),
    (10, 3, 3, '2025-02-01 00:00:00+00:00', 'Member'),
    (11, 3, 8, '2025-02-01 00:00:00+00:00', 'Member'),
    (12, 3, 13, '2025-02-01 00:00:00+00:00', 'Member'),
    (13, 3, 18, '2025-02-01 00:00:00+00:00', 'Member'),
    (14, 3, 23, '2025-02-01 00:00:00+00:00', 'Member'),
    (15, 4, 2, '2025-02-01 00:00:00+00:00', 'Member'),
    (16, 4, 7, '2025-02-01 00:00:00+00:00', 'Member'),
    (17, 4, 12, '2025-02-01 00:00:00+00:00', 'Member'),
    (18, 4, 17, '2025-02-01 00:00:00+00:00', 'Member'),
    (19, 4, 22, '2025-02-01 00:00:00+00:00', 'Member');
SELECT setval(pg_get_serial_sequence('fe_rv.tblgroupmembers_eoc', 'group_member_id'), COALESCE((SELECT MAX(group_member_id) FROM fe_rv.tblgroupmembers_eoc), 0) + 1, false);

-- fe_rv.tblinteractions_eoc: 24 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblinteractions_eoc (interaction_id, person_id, interaction_date, interaction_type, summary, details, follow_up_required) VALUES
    (1, 1, '2026-09-07 00:00:00+00:00', 'Call', 'Call with person 1', 'Details of the Call interaction number 0.', TRUE),
    (2, 6, '2026-09-06 00:00:00+00:00', 'Email', 'Email with person 6', 'Details of the Email interaction number 1.', FALSE),
    (3, 11, '2026-09-05 00:00:00+00:00', 'Meeting', 'Meeting with person 11', 'Details of the Meeting interaction number 2.', FALSE),
    (4, 16, '2026-09-04 00:00:00+00:00', 'Interview', 'Interview with person 16', 'Details of the Interview interaction number 3.', TRUE),
    (5, 21, '2026-09-03 00:00:00+00:00', 'Call', 'Call with person 21', 'Details of the Call interaction number 4.', FALSE),
    (6, 2, '2026-09-02 00:00:00+00:00', 'Email', 'Email with person 2', 'Details of the Email interaction number 5.', FALSE),
    (7, 7, '2026-09-01 00:00:00+00:00', 'Meeting', 'Meeting with person 7', 'Details of the Meeting interaction number 6.', TRUE),
    (8, 12, '2026-08-31 00:00:00+00:00', 'Interview', 'Interview with person 12', 'Details of the Interview interaction number 7.', FALSE),
    (9, 17, '2026-08-30 00:00:00+00:00', 'Call', 'Call with person 17', 'Details of the Call interaction number 8.', FALSE),
    (10, 22, '2026-08-29 00:00:00+00:00', 'Email', 'Email with person 22', 'Details of the Email interaction number 9.', TRUE),
    (11, 3, '2026-08-28 00:00:00+00:00', 'Meeting', 'Meeting with person 3', 'Details of the Meeting interaction number 10.', FALSE),
    (12, 8, '2026-08-27 00:00:00+00:00', 'Interview', 'Interview with person 8', 'Details of the Interview interaction number 11.', FALSE),
    (13, 13, '2026-08-26 00:00:00+00:00', 'Call', 'Call with person 13', 'Details of the Call interaction number 12.', TRUE),
    (14, 18, '2026-08-25 00:00:00+00:00', 'Email', 'Email with person 18', 'Details of the Email interaction number 13.', FALSE),
    (15, 23, '2026-08-24 00:00:00+00:00', 'Meeting', 'Meeting with person 23', 'Details of the Meeting interaction number 14.', FALSE),
    (16, 4, '2026-08-23 00:00:00+00:00', 'Interview', 'Interview with person 4', 'Details of the Interview interaction number 15.', TRUE),
    (17, 9, '2026-08-22 00:00:00+00:00', 'Call', 'Call with person 9', 'Details of the Call interaction number 16.', FALSE),
    (18, 14, '2026-08-21 00:00:00+00:00', 'Email', 'Email with person 14', 'Details of the Email interaction number 17.', FALSE),
    (19, 19, '2026-08-20 00:00:00+00:00', 'Meeting', 'Meeting with person 19', 'Details of the Meeting interaction number 18.', TRUE),
    (20, 24, '2026-08-19 00:00:00+00:00', 'Interview', 'Interview with person 24', 'Details of the Interview interaction number 19.', FALSE),
    (21, 5, '2026-08-18 00:00:00+00:00', 'Call', 'Call with person 5', 'Details of the Call interaction number 20.', FALSE),
    (22, 10, '2026-08-17 00:00:00+00:00', 'Email', 'Email with person 10', 'Details of the Email interaction number 21.', TRUE),
    (23, 15, '2026-08-16 00:00:00+00:00', 'Meeting', 'Meeting with person 15', 'Details of the Meeting interaction number 22.', FALSE),
    (24, 20, '2026-08-15 00:00:00+00:00', 'Interview', 'Interview with person 20', 'Details of the Interview interaction number 23.', FALSE);
SELECT setval(pg_get_serial_sequence('fe_rv.tblinteractions_eoc', 'interaction_id'), COALESCE((SELECT MAX(interaction_id) FROM fe_rv.tblinteractions_eoc), 0) + 1, false);

-- fe_rv.tbllanguages_eoc: 8 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tbllanguages_eoc (language_id, language_name, native_name) VALUES
    (1, 'English', 'English'),
    (2, 'Spanish', 'Espanol'),
    (3, 'French', 'Francais'),
    (4, 'German', 'Deutsch'),
    (5, 'Hindi', 'Hindi'),
    (6, 'Mandarin', 'Mandarin'),
    (7, 'Arabic', 'Arabic'),
    (8, 'Portuguese', 'Portugues');
SELECT setval(pg_get_serial_sequence('fe_rv.tbllanguages_eoc', 'language_id'), COALESCE((SELECT MAX(language_id) FROM fe_rv.tbllanguages_eoc), 0) + 1, false);

-- fe_rv.tblnotes_eoc: 16 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblnotes_eoc (note_id, person_id, subject, note_text, author, created_date) VALUES
    (1, 1, 'Welcome call notes', 'Note 0 : discussed Welcome call notes and agreed on next steps.', 1, '2026-09-07 00:00:00+00:00'),
    (2, 4, 'Benefits question', 'Note 1 : discussed Benefits question and agreed on next steps.', 2, '2026-09-05 00:00:00+00:00'),
    (3, 7, 'Career development plan', 'Note 2 : discussed Career development plan and agreed on next steps.', 3, '2026-09-03 00:00:00+00:00'),
    (4, 10, 'Salary review note', 'Note 3 : discussed Salary review note and agreed on next steps.', 1, '2026-09-01 00:00:00+00:00'),
    (5, 13, 'Project handoff', 'Note 4 : discussed Project handoff and agreed on next steps.', 2, '2026-08-30 00:00:00+00:00'),
    (6, 16, 'Customer feedback', 'Note 5 : discussed Customer feedback and agreed on next steps.', 3, '2026-08-28 00:00:00+00:00'),
    (7, 19, 'Training follow-up', 'Note 6 : discussed Training follow-up and agreed on next steps.', 1, '2026-08-26 00:00:00+00:00'),
    (8, 22, 'Relocation request', 'Note 7 : discussed Relocation request and agreed on next steps.', 2, '2026-08-24 00:00:00+00:00'),
    (9, 1, 'Welcome call notes', 'Note 8 : discussed Welcome call notes and agreed on next steps.', 3, '2026-08-22 00:00:00+00:00'),
    (10, 4, 'Benefits question', 'Note 9 : discussed Benefits question and agreed on next steps.', 1, '2026-08-20 00:00:00+00:00'),
    (11, 7, 'Career development plan', 'Note 10 : discussed Career development plan and agreed on next steps.', 2, '2026-08-18 00:00:00+00:00'),
    (12, 10, 'Salary review note', 'Note 11 : discussed Salary review note and agreed on next steps.', 3, '2026-08-16 00:00:00+00:00'),
    (13, 13, 'Project handoff', 'Note 12 : discussed Project handoff and agreed on next steps.', 1, '2026-08-14 00:00:00+00:00'),
    (14, 16, 'Customer feedback', 'Note 13 : discussed Customer feedback and agreed on next steps.', 2, '2026-08-12 00:00:00+00:00'),
    (15, 19, 'Training follow-up', 'Note 14 : discussed Training follow-up and agreed on next steps.', 3, '2026-08-10 00:00:00+00:00'),
    (16, 22, 'Relocation request', 'Note 15 : discussed Relocation request and agreed on next steps.', 1, '2026-08-08 00:00:00+00:00');
SELECT setval(pg_get_serial_sequence('fe_rv.tblnotes_eoc', 'note_id'), COALESCE((SELECT MAX(note_id) FROM fe_rv.tblnotes_eoc), 0) + 1, false);

-- fe_rv.tblpersonlanguages_eoc: 40 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblpersonlanguages_eoc (person_language_id, person_id, language_id, fluency) VALUES
    (1, 1, 1, 'Native'),
    (2, 2, 1, 'Fluent'),
    (3, 2, 3, 'Basic'),
    (4, 3, 1, 'Native'),
    (5, 3, 4, 'Intermediate'),
    (6, 4, 1, 'Fluent'),
    (7, 5, 1, 'Native'),
    (8, 5, 6, 'Intermediate'),
    (9, 6, 1, 'Fluent'),
    (10, 6, 7, 'Basic'),
    (11, 7, 1, 'Native'),
    (12, 8, 1, 'Fluent'),
    (13, 8, 2, 'Basic'),
    (14, 9, 1, 'Native'),
    (15, 9, 3, 'Intermediate'),
    (16, 10, 1, 'Fluent'),
    (17, 11, 1, 'Native'),
    (18, 11, 5, 'Intermediate'),
    (19, 12, 1, 'Fluent'),
    (20, 12, 6, 'Basic'),
    (21, 13, 1, 'Native'),
    (22, 14, 1, 'Fluent'),
    (23, 14, 8, 'Basic'),
    (24, 15, 1, 'Native'),
    (25, 15, 2, 'Intermediate'),
    (26, 16, 1, 'Fluent'),
    (27, 17, 1, 'Native'),
    (28, 17, 4, 'Intermediate'),
    (29, 18, 1, 'Fluent'),
    (30, 18, 5, 'Basic'),
    (31, 19, 1, 'Native'),
    (32, 20, 1, 'Fluent'),
    (33, 20, 7, 'Basic'),
    (34, 21, 1, 'Native'),
    (35, 21, 8, 'Intermediate'),
    (36, 22, 1, 'Fluent'),
    (37, 23, 1, 'Native'),
    (38, 23, 3, 'Intermediate'),
    (39, 24, 1, 'Fluent'),
    (40, 24, 4, 'Basic');
SELECT setval(pg_get_serial_sequence('fe_rv.tblpersonlanguages_eoc', 'person_language_id'), COALESCE((SELECT MAX(person_language_id) FROM fe_rv.tblpersonlanguages_eoc), 0) + 1, false);

-- fe_rv.tblpersonrelationships_eoc: 10 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblpersonrelationships_eoc (relationship_id, person_id, related_person_id, relationship_type, notes) VALUES
    (1, 1, 9, 'Spouse', 'Sample relationship'),
    (2, 2, 10, 'Sibling', 'Sample relationship'),
    (3, 3, 11, 'Colleague', 'Sample relationship'),
    (4, 4, 12, 'Mentor', 'Sample relationship'),
    (5, 5, 13, 'Mentee', 'Sample relationship'),
    (6, 6, 14, 'Cousin', 'Sample relationship'),
    (7, 7, 15, 'Colleague', 'Sample relationship'),
    (8, 8, 16, 'Friend', 'Sample relationship'),
    (9, 17, 20, 'Colleague', 'Sample relationship'),
    (10, 18, 21, 'Friend', 'Sample relationship');
SELECT setval(pg_get_serial_sequence('fe_rv.tblpersonrelationships_eoc', 'relationship_id'), COALESCE((SELECT MAX(relationship_id) FROM fe_rv.tblpersonrelationships_eoc), 0) + 1, false);

-- fe_rv.tblskills_eoc: 14 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblskills_eoc (skill_id, skill_name, skill_category, description) VALUES
    (1, 'SQL', 'Technical', 'Skill: SQL'),
    (2, 'C#', 'Technical', 'Skill: C#'),
    (3, 'Java', 'Technical', 'Skill: Java'),
    (4, 'Python', 'Technical', 'Skill: Python'),
    (5, 'React', 'Technical', 'Skill: React'),
    (6, 'Project Management', 'Professional', 'Skill: Project Management'),
    (7, 'Communication', 'Soft Skills', 'Skill: Communication'),
    (8, 'Excel', 'Technical', 'Skill: Excel'),
    (9, 'Data Analysis', 'Technical', 'Skill: Data Analysis'),
    (10, 'Leadership', 'Soft Skills', 'Skill: Leadership'),
    (11, 'Customer Service', 'Soft Skills', 'Skill: Customer Service'),
    (12, 'Negotiation', 'Soft Skills', 'Skill: Negotiation'),
    (13, 'DevOps', 'Technical', 'Skill: DevOps'),
    (14, 'Automated Testing', 'Technical', 'Skill: Automated Testing');
SELECT setval(pg_get_serial_sequence('fe_rv.tblskills_eoc', 'skill_id'), COALESCE((SELECT MAX(skill_id) FROM fe_rv.tblskills_eoc), 0) + 1, false);

-- fe_rv.tblpersonskills_eoc: 72 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblpersonskills_eoc (person_skill_id, person_id, skill_id, proficiency_level, years_experience, certified) VALUES
    (1, 1, 1, 'Beginner', 1.0, TRUE),
    (2, 1, 6, 'Intermediate', 1.0, FALSE),
    (3, 2, 8, 'Beginner', 1.0, FALSE),
    (4, 2, 13, 'Intermediate', 2.0, FALSE),
    (5, 2, 4, 'Advanced', 3.0, TRUE),
    (6, 3, 1, 'Beginner', 1.0, FALSE),
    (7, 3, 6, 'Intermediate', 3.0, TRUE),
    (8, 3, 11, 'Advanced', 5.0, FALSE),
    (9, 3, 2, 'Expert', 7.0, FALSE),
    (10, 4, 8, 'Beginner', 1.0, TRUE),
    (11, 4, 13, 'Intermediate', 4.0, FALSE),
    (12, 5, 1, 'Beginner', 1.0, FALSE),
    (13, 5, 6, 'Intermediate', 5.0, FALSE),
    (14, 5, 11, 'Advanced', 9.0, TRUE),
    (15, 6, 8, 'Beginner', 1.0, FALSE),
    (16, 6, 13, 'Intermediate', 6.0, TRUE),
    (17, 6, 4, 'Advanced', 11.0, FALSE),
    (18, 6, 9, 'Expert', 1.0, FALSE),
    (19, 7, 1, 'Beginner', 1.0, TRUE),
    (20, 7, 6, 'Intermediate', 7.0, FALSE),
    (21, 8, 8, 'Beginner', 1.0, FALSE),
    (22, 8, 13, 'Intermediate', 8.0, FALSE),
    (23, 8, 4, 'Advanced', 15.0, TRUE),
    (24, 9, 1, 'Beginner', 1.0, FALSE),
    (25, 9, 6, 'Intermediate', 9.0, TRUE),
    (26, 9, 11, 'Advanced', 2.0, FALSE),
    (27, 9, 2, 'Expert', 10.0, FALSE),
    (28, 10, 8, 'Beginner', 1.0, TRUE),
    (29, 10, 13, 'Intermediate', 10.0, FALSE),
    (30, 11, 1, 'Beginner', 1.0, FALSE),
    (31, 11, 6, 'Intermediate', 11.0, FALSE),
    (32, 11, 11, 'Advanced', 6.0, TRUE),
    (33, 12, 8, 'Beginner', 1.0, FALSE),
    (34, 12, 13, 'Intermediate', 12.0, TRUE),
    (35, 12, 4, 'Advanced', 8.0, FALSE),
    (36, 12, 9, 'Expert', 4.0, FALSE),
    (37, 13, 1, 'Beginner', 1.0, TRUE),
    (38, 13, 6, 'Intermediate', 13.0, FALSE),
    (39, 14, 8, 'Beginner', 1.0, FALSE),
    (40, 14, 13, 'Intermediate', 14.0, FALSE),
    (41, 14, 4, 'Advanced', 12.0, TRUE),
    (42, 15, 1, 'Beginner', 1.0, FALSE),
    (43, 15, 6, 'Intermediate', 15.0, TRUE),
    (44, 15, 11, 'Advanced', 14.0, FALSE),
    (45, 15, 2, 'Expert', 13.0, FALSE),
    (46, 16, 8, 'Beginner', 1.0, TRUE),
    (47, 16, 13, 'Intermediate', 1.0, FALSE),
    (48, 17, 1, 'Beginner', 1.0, FALSE),
    (49, 17, 6, 'Intermediate', 2.0, FALSE),
    (50, 17, 11, 'Advanced', 3.0, TRUE),
    (51, 18, 8, 'Beginner', 1.0, FALSE),
    (52, 18, 13, 'Intermediate', 3.0, TRUE),
    (53, 18, 4, 'Advanced', 5.0, FALSE),
    (54, 18, 9, 'Expert', 7.0, FALSE),
    (55, 19, 1, 'Beginner', 1.0, TRUE),
    (56, 19, 6, 'Intermediate', 4.0, FALSE),
    (57, 20, 8, 'Beginner', 1.0, FALSE),
    (58, 20, 13, 'Intermediate', 5.0, FALSE),
    (59, 20, 4, 'Advanced', 9.0, TRUE),
    (60, 21, 1, 'Beginner', 1.0, FALSE),
    (61, 21, 6, 'Intermediate', 6.0, TRUE),
    (62, 21, 11, 'Advanced', 11.0, FALSE),
    (63, 21, 2, 'Expert', 1.0, FALSE),
    (64, 22, 8, 'Beginner', 1.0, TRUE),
    (65, 22, 13, 'Intermediate', 7.0, FALSE),
    (66, 23, 1, 'Beginner', 1.0, FALSE),
    (67, 23, 6, 'Intermediate', 8.0, FALSE),
    (68, 23, 11, 'Advanced', 15.0, TRUE),
    (69, 24, 8, 'Beginner', 1.0, FALSE),
    (70, 24, 13, 'Intermediate', 9.0, TRUE),
    (71, 24, 4, 'Advanced', 2.0, FALSE),
    (72, 24, 9, 'Expert', 10.0, FALSE);
SELECT setval(pg_get_serial_sequence('fe_rv.tblpersonskills_eoc', 'person_skill_id'), COALESCE((SELECT MAX(person_skill_id) FROM fe_rv.tblpersonskills_eoc), 0) + 1, false);

-- fe_rv.tblphonetypes_eoc: 4 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblphonetypes_eoc (phone_type_id, type_name) VALUES
    (1, 'Mobile'),
    (2, 'Home'),
    (3, 'Work'),
    (4, 'Fax');
SELECT setval(pg_get_serial_sequence('fe_rv.tblphonetypes_eoc', 'phone_type_id'), COALESCE((SELECT MAX(phone_type_id) FROM fe_rv.tblphonetypes_eoc), 0) + 1, false);

-- fe_rv.tblphonenumbers_eoc: 48 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblphonenumbers_eoc (phone_id, person_id, phone_type_id, phone_number, extension, is_primary) VALUES
    (1, 1, 1, '+1-555-011', NULL, TRUE),
    (2, 1, 3, '+1-555-021', '11', FALSE),
    (3, 2, 1, '+1-555-012', NULL, TRUE),
    (4, 2, 3, '+1-555-022', '12', FALSE),
    (5, 3, 1, '+1-555-013', NULL, TRUE),
    (6, 3, 3, '+1-555-023', '13', FALSE),
    (7, 4, 1, '+1-555-014', NULL, TRUE),
    (8, 4, 3, '+1-555-024', '14', FALSE),
    (9, 5, 1, '+1-555-015', NULL, TRUE),
    (10, 5, 3, '+1-555-025', '15', FALSE),
    (11, 6, 1, '+1-555-016', NULL, TRUE),
    (12, 6, 3, '+1-555-026', '16', FALSE),
    (13, 7, 1, '+1-555-017', NULL, TRUE),
    (14, 7, 3, '+1-555-027', '17', FALSE),
    (15, 8, 1, '+1-555-018', NULL, TRUE),
    (16, 8, 3, '+1-555-028', '18', FALSE),
    (17, 9, 1, '+1-555-019', NULL, TRUE),
    (18, 9, 3, '+1-555-029', '19', FALSE),
    (19, 10, 1, '+1-555-0110', NULL, TRUE),
    (20, 10, 3, '+1-555-0210', '11', FALSE),
    (21, 11, 1, '+1-555-0111', NULL, TRUE),
    (22, 11, 3, '+1-555-0211', '12', FALSE),
    (23, 12, 1, '+1-555-0112', NULL, TRUE),
    (24, 12, 3, '+1-555-0212', '13', FALSE),
    (25, 13, 1, '+1-555-0113', NULL, TRUE),
    (26, 13, 3, '+1-555-0213', '14', FALSE),
    (27, 14, 1, '+1-555-0114', NULL, TRUE),
    (28, 14, 3, '+1-555-0214', '15', FALSE),
    (29, 15, 1, '+1-555-0115', NULL, TRUE),
    (30, 15, 3, '+1-555-0215', '16', FALSE),
    (31, 16, 1, '+1-555-0116', NULL, TRUE),
    (32, 16, 3, '+1-555-0216', '17', FALSE),
    (33, 17, 1, '+1-555-0117', NULL, TRUE),
    (34, 17, 3, '+1-555-0217', '18', FALSE),
    (35, 18, 1, '+1-555-0118', NULL, TRUE),
    (36, 18, 3, '+1-555-0218', '19', FALSE),
    (37, 19, 1, '+1-555-0119', NULL, TRUE),
    (38, 19, 3, '+1-555-0219', '11', FALSE),
    (39, 20, 1, '+1-555-0120', NULL, TRUE),
    (40, 20, 3, '+1-555-0220', '12', FALSE),
    (41, 21, 1, '+1-555-0121', NULL, TRUE),
    (42, 21, 3, '+1-555-0221', '13', FALSE),
    (43, 22, 1, '+1-555-0122', NULL, TRUE),
    (44, 22, 3, '+1-555-0222', '14', FALSE),
    (45, 23, 1, '+1-555-0123', NULL, TRUE),
    (46, 23, 3, '+1-555-0223', '15', FALSE),
    (47, 24, 1, '+1-555-0124', NULL, TRUE),
    (48, 24, 3, '+1-555-0224', '16', FALSE);
SELECT setval(pg_get_serial_sequence('fe_rv.tblphonenumbers_eoc', 'phone_id'), COALESCE((SELECT MAX(phone_id) FROM fe_rv.tblphonenumbers_eoc), 0) + 1, false);

-- fe_rv.tblsystemsettings_eoc: 6 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tblsystemsettings_eoc (setting_id, setting_name, setting_value, description) VALUES
    (1, 'CompanyName', 'People Manager Demo Inc', 'Displayed in the app title bar'),
    (2, 'FiscalYearStart', '01-01', 'Fiscal year start (MM-DD)'),
    (3, 'DefaultCountry', '1', 'Default country for new addresses'),
    (4, 'SupportEmail', 'support@example.com', 'Support contact'),
    (5, 'MaxUploadMB', '25', 'Maximum document upload size'),
    (6, 'DateFormat', 'yyyy-MM-dd', 'Preferred date format');
SELECT setval(pg_get_serial_sequence('fe_rv.tblsystemsettings_eoc', 'setting_id'), COALESCE((SELECT MAX(setting_id) FROM fe_rv.tblsystemsettings_eoc), 0) + 1, false);

-- fe_rv.tbltaskpriorities_eoc: 4 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tbltaskpriorities_eoc (priority_id, priority_name, color) VALUES
    (1, 'Low', '#70AD47'),
    (2, 'Medium', '#FFC000'),
    (3, 'High', '#ED7D31'),
    (4, 'Critical', '#C00000');
SELECT setval(pg_get_serial_sequence('fe_rv.tbltaskpriorities_eoc', 'priority_id'), COALESCE((SELECT MAX(priority_id) FROM fe_rv.tbltaskpriorities_eoc), 0) + 1, false);

-- fe_rv.tbltaskstatuses_eoc: 4 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tbltaskstatuses_eoc (status_id, status_name) VALUES
    (1, 'Open'),
    (2, 'In Progress'),
    (3, 'Completed'),
    (4, 'Cancelled');
SELECT setval(pg_get_serial_sequence('fe_rv.tbltaskstatuses_eoc', 'status_id'), COALESCE((SELECT MAX(status_id) FROM fe_rv.tbltaskstatuses_eoc), 0) + 1, false);

-- fe_rv.tbltasks_eoc: 16 row(s) from MS Access database (cached)
INSERT INTO fe_rv.tbltasks_eoc (task_id, person_id, title, description, due_date, priority_id, status_id, assigned_to, created_date, completed_date) VALUES
    (1, 1, 'Prepare Q3 report', 'Task: Prepare Q3 report', '2026-08-18 00:00:00+00:00', 1, 1, 1, '2025-06-01 00:00:00+00:00', NULL),
    (2, 2, 'Update employee handbook', 'Task: Update employee handbook', '2026-08-21 00:00:00+00:00', 2, 1, 2, '2025-06-01 00:00:00+00:00', NULL),
    (3, 3, 'Schedule interviews', 'Task: Schedule interviews', '2026-08-24 00:00:00+00:00', 3, 2, 3, '2025-06-01 00:00:00+00:00', NULL),
    (4, 4, 'Review benefits enrollment', 'Task: Review benefits enrollment', '2026-08-27 00:00:00+00:00', 4, 2, 1, '2025-06-01 00:00:00+00:00', NULL),
    (5, 5, 'Onboard new hire', 'Task: Onboard new hire', '2026-08-30 00:00:00+00:00', 1, 2, 2, '2025-06-01 00:00:00+00:00', NULL),
    (6, 6, 'Complete safety training', 'Task: Complete safety training', '2026-09-02 00:00:00+00:00', 2, 3, 3, '2025-06-01 00:00:00+00:00', '2026-09-04 00:00:00+00:00'),
    (7, 7, 'Audit contact records', 'Task: Audit contact records', '2026-09-05 00:00:00+00:00', 3, 3, 1, '2025-06-01 00:00:00+00:00', '2026-09-07 00:00:00+00:00'),
    (8, 8, 'Plan team building event', 'Task: Plan team building event', '2026-09-08 00:00:00+00:00', 4, 3, 2, '2025-06-01 00:00:00+00:00', '2026-09-10 00:00:00+00:00'),
    (9, 9, 'Process expense reports', 'Task: Process expense reports', '2026-09-11 00:00:00+00:00', 1, 4, 3, '2025-06-01 00:00:00+00:00', NULL),
    (10, 10, 'Update org chart', 'Task: Update org chart', '2026-09-14 00:00:00+00:00', 2, 1, 1, '2025-06-01 00:00:00+00:00', NULL),
    (11, 11, 'Draft policy update', 'Task: Draft policy update', '2026-09-17 00:00:00+00:00', 3, 2, 2, '2025-06-01 00:00:00+00:00', NULL),
    (12, 12, 'Coordinate client visit', 'Task: Coordinate client visit', '2026-09-20 00:00:00+00:00', 4, 3, 3, '2025-06-01 00:00:00+00:00', '2026-09-22 00:00:00+00:00'),
    (13, 13, 'Renew software licenses', 'Task: Renew software licenses', '2026-09-23 00:00:00+00:00', 1, 1, 1, '2025-06-01 00:00:00+00:00', NULL),
    (14, 14, 'Prepare payroll summary', 'Task: Prepare payroll summary', '2026-09-26 00:00:00+00:00', 2, 3, 2, '2025-06-01 00:00:00+00:00', '2026-09-28 00:00:00+00:00'),
    (15, 15, 'Organize training session', 'Task: Organize training session', '2026-09-29 00:00:00+00:00', 3, 2, 3, '2025-06-01 00:00:00+00:00', NULL),
    (16, 16, 'Review job descriptions', 'Task: Review job descriptions', '2026-10-02 00:00:00+00:00', 4, 1, 1, '2025-06-01 00:00:00+00:00', NULL);
SELECT setval(pg_get_serial_sequence('fe_rv.tbltasks_eoc', 'task_id'), COALESCE((SELECT MAX(task_id) FROM fe_rv.tbltasks_eoc), 0) + 1, false);

COMMIT;
