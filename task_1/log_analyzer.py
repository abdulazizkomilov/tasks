import re

from enum import Enum
from pathlib import Path
from dataclasses import dataclass
from abc import ABC, abstractmethod
from collections import defaultdict, Counter
from typing import Iterator, Dict, Tuple, Set


class LogFormat(Enum):
    """Supported log formats"""
    APACHE_COMBINED = r'(?P<ip>\S+) \S+ \S+ \[(?P<timestamp>[^\]]+)\] "(?P<method>\S+) (?P<endpoint>\S+) \S+" \d+ \S+ \S+ \S+'
    APACHE_COMMON = r'(?P<ip>\S+) \S+ \S+ \[(?P<timestamp>[^\]]+)\] "(?P<method>\S+) (?P<endpoint>\S+) \S+" (?P<status>\d+) (?P<size>\S+)'
    NGINX = r'(?P<ip>\S+) - \S+ \[(?P<timestamp>[^\]]+)\] "(?P<method>\S+) (?P<endpoint>\S+) \S+" (?P<status>\d+) (?P<size>\S+)'


@dataclass
class LogEntry:
    """Immutable log entry representation"""
    ip: str
    timestamp: str
    method: str
    endpoint: str
    
    def __hash__(self):
        return hash((self.ip, self.endpoint))


class LogParser(ABC):
    """Abstract parser - Single Responsibility + Interface Segregation"""
    
    @abstractmethod
    def parse(self, line: str) -> LogEntry | None:
        """Parse single log line"""
        pass
    
    @abstractmethod
    def supports_format(self, sample_line: str) -> bool:
        """Check if parser supports this format"""
        pass


class RegexLogParser(LogParser):
    """Regex-based log parser - can be extended for different formats"""
    
    def __init__(self, pattern: str):
        self.pattern = re.compile(pattern)
    
    def parse(self, line: str) -> LogEntry | None:
        try:
            match = self.pattern.match(line)
            if not match:
                return None

            groups = match.groupdict()
            return LogEntry(
                ip=groups.get('ip', ''),
                timestamp=groups.get('timestamp', ''),
                method=groups.get('method', ''),
                endpoint=groups.get('endpoint', '')
            )
        except (AttributeError, KeyError):
            return None

    def supports_format(self, sample_line: str) -> bool:
        return bool(self.pattern.match(sample_line))


class LogReader:
    """Reads log file with streaming - memory efficient"""

    def __init__(self, file_path: Path, chunk_size: int = 8192):
        self.file_path = file_path
        self.chunk_size = chunk_size
    
    def stream_lines(self) -> Iterator[str]:
        """Generator - memory efficient streaming"""
        with open(self.file_path, 'r', encoding='utf-8', errors='ignore') as f:
            while True:
                chunk = f.read(self.chunk_size)
                if not chunk:
                    break
                for line in chunk.split('\n'):
                    if line.strip():
                        yield line


class ParserFactory:
    """Factory pattern - helps choose right parser"""
    
    _parsers = [
        RegexLogParser(LogFormat.APACHE_COMBINED.value),
        RegexLogParser(LogFormat.NGINX.value),
        RegexLogParser(LogFormat.APACHE_COMMON.value),
    ]

    @classmethod
    def detect_and_create(cls, sample_line: str) -> LogParser:
        """Detect log format and return appropriate parser"""
        for parser in cls._parsers:
            if parser.supports_format(sample_line):
                return parser

        return cls._parsers[0]


class LogAnalyzer:
    """Main analyzer - orchestrates analysis"""
    
    def __init__(self, parser: LogParser):
        self.parser = parser
        self.unique_ips: Set[str] = set()
        self.endpoint_counter: Counter = Counter()
        self.hourly_requests: Dict[str, int] = defaultdict(int)
        self.total_lines = 0
        self.parse_errors = 0
    
    def process_stream(self, line_iterator: Iterator[str]) -> None:
        """Process log entries from stream"""
        for line in line_iterator:
            self.total_lines += 1
            
            entry = self.parser.parse(line)
            if entry is None:
                self.parse_errors += 1
                continue
            
            self._update_stats(entry)
    
    def _update_stats(self, entry: LogEntry) -> None:
        """Update internal statistics"""
        self.unique_ips.add(entry.ip)

        self.endpoint_counter[entry.endpoint] += 1

        hour = self._extract_hour(entry.timestamp)
        if hour:
            self.hourly_requests[hour] += 1
    
    @staticmethod
    def _extract_hour(timestamp: str) -> str | None:
        """
        Extract hour from timestamp - handles different formats
        Apache/Nginx format: 10/Oct/2000:13:55:36 +0000
        """
        try:
            if '/' in timestamp and ':' in timestamp:
                parts = timestamp.split(':')
                day_info = parts[0]
                hour = parts[1]

                date_parts = day_info.split('/')
                if len(date_parts) >= 3:
                    return f"{date_parts[2]}-{date_parts[1]} {hour}:00"
        except (IndexError, ValueError):
            pass
        
        return None
    
    def get_top_endpoints(self, n: int = 10) -> list[Tuple[str, int]]:
        """Get top N endpoints - most efficient"""
        return self.endpoint_counter.most_common(n)
    
    def get_unique_ips_count(self) -> int:
        """Get unique IPs count"""
        return len(self.unique_ips)
    
    def get_hourly_summary(self) -> Dict[str, int]:
        """Get requests per hour"""
        return dict(sorted(self.hourly_requests.items()))
    
    def get_stats(self) -> Dict:
        """Get comprehensive statistics"""
        return {
            'total_lines_processed': self.total_lines,
            'parse_errors': self.parse_errors,
            'unique_ips': self.get_unique_ips_count(),
            'top_endpoints': self.get_top_endpoints(10),
            'hourly_requests': self.get_hourly_summary(),
            'error_rate': f"{(self.parse_errors/self.total_lines)*100:.2f}%" if self.total_lines > 0 else "0%"
        }


class LogAnalyzerService:
    """High-level service - orchestrates the workflow"""
    
    def __init__(self, log_file: Path):
        self.log_file = log_file
    
    def analyze(self) -> Dict:
        """Complete analysis workflow"""
        reader = LogReader(self.log_file)
        line_iter = reader.stream_lines()
        
        try:
            sample_line = next(line_iter)
            parser = ParserFactory.detect_and_create(sample_line)
            print(f"✓ Log format detected: {parser.__class__.__name__}")
        except StopIteration:
            raise ValueError("Log file is empty")

        analyzer = LogAnalyzer(parser)

        def with_sample():
            yield sample_line
            yield from line_iter
        
        analyzer.process_stream(with_sample())

        return analyzer.get_stats()
