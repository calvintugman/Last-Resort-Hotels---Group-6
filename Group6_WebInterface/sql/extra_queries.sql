-- Extra queries that add context to the main eight on the web pages.

-- Extra A: Occupancy by day of the week
-- Which nights of the week are fullest?
WITH RECURSIVE days(d) AS (
    SELECT '2026-06-01'
    UNION ALL
    SELECT date(d, '+1 day') FROM days WHERE d < '2026-11-16'
),
nightly AS (
    SELECT d,
           (SELECT COUNT(*) FROM room_assignment
            WHERE date(checkInDateTime) <= d
              AND d < date(checkOutDateTime)) AS occupied
    FROM days
)
SELECT strftime('%w', d) AS weekday,
       ROUND(100.0 * SUM(occupied) /
             (COUNT(*) * (SELECT COUNT(*) FROM room
                          WHERE roomUse IN ('Sleeping', 'Suite'))), 1) AS occupancyPct
FROM nightly
GROUP BY weekday
ORDER BY weekday;

-- Extra B: Overlapping stays for the most frequent guests
-- How many of a guest's stays overlap another stay booked under the same name?
SELECT party.partyName,
       COUNT(*) AS overlappingStays
FROM reservation AS a
JOIN party ON a.partyId = party.partyId
WHERE a.status = 'Checked Out'
  AND EXISTS (SELECT 1 FROM reservation AS b
              WHERE b.partyId = a.partyId
                AND b.status = 'Checked Out'
                AND b.reservationId <> a.reservationId
                AND b.startDate < a.endDate
                AND a.startDate < b.endDate)
  AND party.partyType = 'Individual'
GROUP BY party.partyId, party.partyName;

-- Extra C: Denied card swipes by type of door
-- Are people being turned away at facilities or at room doors?
SELECT CASE WHEN card_reader.roomId IS NULL THEN 'Facility' ELSE 'Room' END AS doorType,
       COUNT(*) AS swipes,
       SUM(access_log.accessGranted = 0) AS denied
FROM access_log
JOIN card_reader ON access_log.readerId = card_reader.readerId
GROUP BY doorType;
