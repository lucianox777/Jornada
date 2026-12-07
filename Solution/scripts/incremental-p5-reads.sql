SELECT SUM(f.num_of_reads) AS file_reads, SUM(f.num_of_bytes_read) AS bytes_read,
    (SELECT cntr_value FROM sys.dm_os_performance_counters
     WHERE RTRIM(object_name) LIKE '%:Buffer Manager' AND counter_name = 'Page lookups/sec') AS page_lookups
FROM sys.dm_io_virtual_file_stats(DB_ID(), NULL) AS f;
