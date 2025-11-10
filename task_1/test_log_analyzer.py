import unittest
import tempfile
from pathlib import Path
from log_analyzer import (
    LogEntry, RegexLogParser, LogFormat,
    LogReader, ParserFactory, LogAnalyzer, LogAnalyzerService
)


class TestLogEntry(unittest.TestCase):
    """Test immutable LogEntry dataclass"""
    
    def test_log_entry_creation(self):
        entry = LogEntry(
            ip="192.168.1.1",
            timestamp="10/Oct/2000:13:55:36",
            method="GET",
            endpoint="/api/users"
        )
        self.assertEqual(entry.ip, "192.168.1.1")
        self.assertEqual(entry.endpoint, "/api/users")
    
    def test_log_entry_hashable(self):
        """Test that LogEntry can be used in sets/dicts"""
        entry1 = LogEntry("192.168.1.1", "10/Oct/2000:13:55:36", "GET", "/api/users")
        entry2 = LogEntry("192.168.1.1", "10/Oct/2000:13:55:36", "GET", "/api/users")
        entry3 = LogEntry("192.168.1.2", "10/Oct/2000:13:55:37", "GET", "/api/users")
        
        entries_set = {entry1, entry2, entry3}
        self.assertEqual(len(entries_set), 2)


class TestRegexLogParser(unittest.TestCase):
    """Test regex parser - Single Responsibility"""
    
    def setUp(self):
        self.parser = RegexLogParser(LogFormat.APACHE_COMBINED.value)
    
    def test_parse_valid_apache_line(self):
        line = '192.168.1.1 - - [10/Oct/2000:13:55:36 +0000] "GET /api/users HTTP/1.1" 200 1234 "-" "Mozilla/5.0"'
        
        entry = self.parser.parse(line)
        
        self.assertIsNotNone(entry)
        self.assertEqual(entry.ip, "192.168.1.1")
        self.assertEqual(entry.method, "GET")
        self.assertEqual(entry.endpoint, "/api/users")
    
    def test_parse_invalid_line(self):
        line = "invalid log line format"
        entry = self.parser.parse(line)
        
        self.assertIsNone(entry)
    
    def test_supports_format(self):
        valid_line = '192.168.1.1 - - [10/Oct/2000:13:55:36 +0000] "GET /api/users HTTP/1.1" 200 1234 "-" "Mozilla/5.0"'
        self.assertTrue(self.parser.supports_format(valid_line))
        
        invalid_line = "invalid"
        self.assertFalse(self.parser.supports_format(invalid_line))


class TestParserFactory(unittest.TestCase):
    """Test factory pattern - Open/Closed principle"""
    
    def test_detect_apache_combined(self):
        line = '192.168.1.1 - - [10/Oct/2000:13:55:36 +0000] "GET /api/users HTTP/1.1" 200 1234 "-" "Mozilla/5.0"'
        parser = ParserFactory.detect_and_create(line)
        
        self.assertIsNotNone(parser)
        self.assertIsInstance(parser, RegexLogParser)
    
    def test_detect_nginx(self):
        line = '192.168.1.1 - - [10/Oct/2000:13:55:36 +0000] "GET /api/users HTTP/1.1" 200 1234'
        parser = ParserFactory.detect_and_create(line)
        
        self.assertIsNotNone(parser)
        self.assertIsInstance(parser, RegexLogParser)


class TestLogReader(unittest.TestCase):
    """Test streaming reader - memory efficiency"""

    def test_stream_lines(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            f.write("line1\nline2\nline3")
            temp_path = f.name

        try:
            reader = LogReader(Path(temp_path), chunk_size=10)
            lines = list(reader.stream_lines())

            self.assertGreaterEqual(len(lines), 3)
            self.assertEqual(lines[0], "line1")
            self.assertIn("line3", lines)
        finally:
            Path(temp_path).unlink()
    
    def test_stream_empty_file(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            temp_path = f.name
        
        try:
            reader = LogReader(Path(temp_path))
            lines = list(reader.stream_lines())
            
            self.assertEqual(len(lines), 0)
        finally:
            Path(temp_path).unlink()


class TestLogAnalyzer(unittest.TestCase):
    """Test analyzer - core logic"""
    
    def setUp(self):
        self.parser = RegexLogParser(LogFormat.APACHE_COMBINED.value)
        self.analyzer = LogAnalyzer(self.parser)
    
    def test_process_valid_entries(self):
        lines = [
            '192.168.1.1 - - [10/Oct/2000:13:55:36 +0000] "GET /api/users HTTP/1.1" 200 1234 "-" "Mozilla"',
            '192.168.1.2 - - [10/Oct/2000:13:56:36 +0000] "POST /api/users HTTP/1.1" 201 1234 "-" "Mozilla"',
            '192.168.1.1 - - [10/Oct/2000:13:57:36 +0000] "GET /api/users HTTP/1.1" 200 1234 "-" "Mozilla"',
        ]
        
        self.analyzer.process_stream(iter(lines))
        
        self.assertEqual(self.analyzer.get_unique_ips_count(), 2)
        top = self.analyzer.get_top_endpoints()
        self.assertEqual(top[0][1], 3)

    def test_handle_parse_errors(self):
        lines = [
            'valid line that will fail',
            '192.168.1.1 - - [10/Oct/2000:13:55:36 +0000] "GET /api/users HTTP/1.1" 200 1234 "-" "Mozilla"',
            'another invalid line',
        ]
        
        self.analyzer.process_stream(iter(lines))
        
        self.assertEqual(self.analyzer.total_lines, 3)
        self.assertEqual(self.analyzer.parse_errors, 2)
        self.assertEqual(self.analyzer.get_unique_ips_count(), 1)
    
    def test_extract_hour(self):
        timestamp = "10/Oct/2000:13:55:36 +0000"
        hour = LogAnalyzer._extract_hour(timestamp)
        
        self.assertIsNotNone(hour)
        self.assertIn("13:00", hour)
    
    def test_top_endpoints(self):
        lines = [
            f'192.168.1.{i} - - [10/Oct/2000:13:55:36 +0000] "GET {endpoint} HTTP/1.1" 200 1234 "-" "Mozilla"'
            for i in range(5)
            for endpoint in ['/api/users', '/api/users', '/api/posts', '/api/posts', '/api/posts']
        ]
        
        self.analyzer.process_stream(iter(lines))
        top = self.analyzer.get_top_endpoints(2)
        
        self.assertEqual(len(top), 2)
        self.assertEqual(top[0][0], '/api/posts')


class TestLogAnalyzerService(unittest.TestCase):
    """Integration tests - full workflow"""
    
    def test_full_analysis_workflow(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            for i in range(10):
                f.write(f'192.168.1.{i%3} - - [10/Oct/2000:13:55:36 +0000] "GET /api/users HTTP/1.1" 200 1234 "-" "Mozilla"\n')
            temp_path = f.name
        
        try:
            service = LogAnalyzerService(Path(temp_path))
            stats = service.analyze()
            
            self.assertEqual(stats['total_lines_processed'], 10)
            self.assertEqual(stats['unique_ips'], 3)
            self.assertIn('top_endpoints', stats)
            self.assertIn('hourly_requests', stats)
        finally:
            Path(temp_path).unlink()
    
    def test_empty_file_handling(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            temp_path = f.name
        
        try:
            service = LogAnalyzerService(Path(temp_path))
            
            with self.assertRaises(ValueError):
                service.analyze()
        finally:
            Path(temp_path).unlink()




# ============================================================================ #
#                              PERFORMANCE TESTS                               #
# ============================================================================ #


class TestPerformance(unittest.TestCase):
    """Test memory efficiency and performance"""
    
    def test_large_file_processing(self):
        """Test processing large log file without loading everything in memory"""
        num_entries = 100
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            for i in range(num_entries):
                ip_num = (i % 10)
                f.write(
                    f'192.168.1.{ip_num} - - [10/Oct/2000:13:55:36 +0000] '
                    f'"GET /api/endpoint{i%5} HTTP/1.1" 200 1234 "-" "Mozilla"\n'
                )
            temp_path = f.name

        try:
            service = LogAnalyzerService(Path(temp_path))
            stats = service.analyze()

            self.assertGreater(stats['total_lines_processed'], 0)
            self.assertEqual(stats['unique_ips'], 10)
            self.assertGreater(len(stats['top_endpoints']), 0)
        finally:
            Path(temp_path).unlink()


if __name__ == '__main__':
    unittest.main(verbosity=2)
