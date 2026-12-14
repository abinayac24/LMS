CREATE TABLE devices (device_id integer PRIMARY KEY, specs jsonb NOT NULL);
INSERT INTO devices VALUES
    (1, '{"ram_gb": 16, "ports": ["usb-c", "usb-c", "hdmi"]}'),
    (2, '{"ram_gb": 8}'),
    (3, '{"ram_gb": 32, "ports": ["thunderbolt"]}');

SELECT device_id,
       (specs ->> 'ram_gb')::integer                        AS ram_gb,
       COALESCE(jsonb_array_length(specs -> 'ports'), 0)    AS ports
FROM devices
ORDER BY device_id;
