USE ticketgo;

SET @column_exists = (
    SELECT COUNT(*)
    FROM information_schema.columns
    WHERE table_schema = DATABASE()
        AND table_name = 'users'
        AND column_name = 'uid_code'
);

SET @ddl = IF(
    @column_exists = 0,
    'ALTER TABLE users ADD COLUMN uid_code CHAR(10) NULL AFTER user_id',
    'SELECT 1'
);
PREPARE stmt FROM @ddl;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

UPDATE users
SET uid_code = CASE username
    WHEN 'alice' THEN '7301849265'
    WHEN 'bob' THEN '5184293076'
    WHEN 'cathy' THEN '9462051837'
    WHEN 'david' THEN '2847615039'
    WHEN 'demo_anna' THEN '9037462815'
    WHEN 'demo_ben' THEN '6172948305'
    WHEN 'demo_chloe' THEN '4509281736'
    WHEN 'demo_dylan' THEN '8293017465'
    WHEN 'demo_eva' THEN '1765309482'
    WHEN 'demo_felix' THEN '3948172605'
    WHEN 'demo_grace' THEN '6825049137'
    WHEN 'demo_henry' THEN '2509364817'
    WHEN 'demo_iris' THEN '7416083925'
    WHEN 'demo_jason' THEN '5369271048'
    ELSE uid_code
END
WHERE username IN (
    'alice', 'bob', 'cathy', 'david',
    'demo_anna', 'demo_ben', 'demo_chloe', 'demo_dylan', 'demo_eva',
    'demo_felix', 'demo_grace', 'demo_henry', 'demo_iris', 'demo_jason'
);

UPDATE users
SET uid_code = LPAD(FLOOR(1000000000 + RAND(user_id * 7919) * 9000000000), 10, '0')
WHERE uid_code IS NULL;

SET @index_exists = (
    SELECT COUNT(*)
    FROM information_schema.statistics
    WHERE table_schema = DATABASE()
        AND table_name = 'users'
        AND index_name = 'uid_code'
);

SET @ddl = IF(
    @index_exists = 0,
    'ALTER TABLE users ADD UNIQUE KEY uid_code (uid_code)',
    'SELECT 1'
);
PREPARE stmt FROM @ddl;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

ALTER TABLE users MODIFY uid_code CHAR(10) NOT NULL;
