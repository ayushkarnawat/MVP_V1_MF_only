-- Apply once P1-ad-1's job_registry is merged and migrated.
INSERT INTO job_registry
    (name, "group", display_name, schedule, owner, expected_minutes,
     late_after_minutes, recorded, enabled)
VALUES
    ('journal-nightly', 'journal', 'Journal nightly', '30 2 * * *',
     'journal', 5, 60, true, true)
ON CONFLICT (name) DO UPDATE SET
    schedule = EXCLUDED.schedule, owner = EXCLUDED.owner,
    expected_minutes = EXCLUDED.expected_minutes,
    late_after_minutes = EXCLUDED.late_after_minutes;
