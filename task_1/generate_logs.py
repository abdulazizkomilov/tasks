import random

from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass
from typing import Iterator, List
from enum import Enum


class HTTPMethod(Enum):
    """HTTP methods - type-safe instead of strings"""
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"


class HTTPStatus(Enum):
    """HTTP status codes - type-safe"""
    OK = 200
    CREATED = 201
    NO_CONTENT = 204
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    FORBIDDEN = 403
    NOT_FOUND = 404
    INTERNAL_ERROR = 500
    BAD_GATEWAY = 502
    SERVICE_UNAVAILABLE = 503


@dataclass
class LogGeneratorConfig:
    """Configuration for log generation"""
    
    num_ips: int = 10
    num_entries: int = 100
    base_time: datetime = None
    time_interval_seconds: int = 36
    
    def __post_init__(self):
        if self.base_time is None:
            self.base_time = datetime(2024, 1, 15, 0, 0, 0)

        if self.num_entries < 0:
            raise ValueError("num_entries must be positive")
        if self.num_ips < 1:
            raise ValueError("num_ips must be at least 1")
        if self.time_interval_seconds < 0:
            raise ValueError("time_interval_seconds must be non-negative")


class LogDataProvider:
    """Provides log generation data"""
    
    def __init__(self):
        self._methods = [method.value for method in HTTPMethod]
        self._statuses = [status.value for status in HTTPStatus]
        self._endpoints = [
            "/api/users",
            "/api/posts",
            "/api/comments",
            "/static/css/style.css",
            "/static/js/app.js",
            "/index.html",
            "/dashboard",
            "/api/auth/login",
            "/api/auth/logout",
            "/images/banner.jpg",
        ]
        self._user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
            "Mozilla/5.0 (X11; Linux x86_64)",
            "Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X)",
        ]
    
    def get_ips(self, count: int) -> List[str]:
        """Generate list of IPs - deterministic for testing"""
        return [f"192.168.1.{i % 256}" for i in range(count)]
    
    @property
    def methods(self) -> List[str]:
        return self._methods
    
    @property
    def statuses(self) -> List[int]:
        return self._statuses
    
    @property
    def endpoints(self) -> List[str]:
        return self._endpoints
    
    @property
    def user_agents(self) -> List[str]:
        return self._user_agents


class LogEntryGenerator:
    """Generates individual log entries - Single Responsibility"""

    LOG_FORMAT = '{ip} - - [{timestamp}] "{method} {endpoint} HTTP/1.1" {status} {size} "-" "{user_agent}"'
    
    def __init__(self, data_provider: LogDataProvider):
        self.data_provider = data_provider
    
    def generate(
        self,
        ip: str,
        timestamp: datetime,
        method: str = None,
        endpoint: str = None,
        status: int = None,
        size: int = None,
        user_agent: str = None
    ) -> str:
        """Generate single log entry"""

        method = method or random.choice(self.data_provider.methods)
        endpoint = endpoint or random.choice(self.data_provider.endpoints)
        status = status or random.choice(self.data_provider.statuses)
        user_agent = user_agent or random.choice(self.data_provider.user_agents)
        size = size or random.randint(100, 50000)
        
        timestamp_str = timestamp.strftime("%d/%b/%Y:%H:%M:%S +0000")
        
        return self.LOG_FORMAT.format(
            ip=ip,
            timestamp=timestamp_str,
            method=method,
            endpoint=endpoint,
            status=status,
            size=size,
            user_agent=user_agent
        )


class LogStream:
    """Memory-efficient log stream generator - Iterator Pattern"""
    
    def __init__(
        self,
        config: LogGeneratorConfig,
        data_provider: LogDataProvider,
        entry_generator: LogEntryGenerator
    ):
        self.config = config
        self.data_provider = data_provider
        self.entry_generator = entry_generator
        self.ips = data_provider.get_ips(config.num_ips)
    
    def generate_stream(self) -> Iterator[str]:
        """Yield log entries one at a time - memory efficient"""
        
        for i in range(self.config.num_entries):
            ip = random.choice(self.ips)
            timestamp = self.config.base_time + timedelta(
                seconds=i * self.config.time_interval_seconds
            )
            
            log_entry = self.entry_generator.generate(ip, timestamp)
            yield log_entry


class LogFileWriter:
    """Writes logs to file - Single Responsibility"""
    
    def __init__(self, chunk_size: int = 8192):
        self.chunk_size = chunk_size
    
    def write(self, filename: str, log_stream: Iterator[str]) -> int:
        """Write log stream to file, return count of entries written"""
        
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        
        count = 0
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                for log_entry in log_stream:
                    f.write(log_entry + '\n')
                    count += 1

            return count
        except IOError as e:
            raise IOError(f"Failed to write logs to {filename}: {e}")


class LogGenerator:
    """Main facade - orchestrates log generation"""
    
    def __init__(self):
        self.data_provider = LogDataProvider()
        self.entry_generator = LogEntryGenerator(self.data_provider)
        self.file_writer = LogFileWriter()
    
    def generate(
        self,
        filename: str,
        num_entries: int = 100,
        num_ips: int = 10,
        base_time: datetime = None,
        time_interval: int = 36
    ) -> int:
        """
        Generate log file
        
        Args:
            filename: Output file path
            num_entries: Number of log entries
            num_ips: Number of unique IPs
            base_time: Starting timestamp
            time_interval: Seconds between entries
        
        Returns:
            Number of entries generated
        """

        config = LogGeneratorConfig(
            num_ips=num_ips,
            num_entries=num_entries,
            base_time=base_time,
            time_interval_seconds=time_interval
        )

        log_stream = LogStream(config, self.data_provider, self.entry_generator)

        count = self.file_writer.write(filename, log_stream.generate_stream())
        
        print(f"✓ Generated {count:,} log entries in {filename}")
        
        return count


def main():
    generator = LogGenerator()

    generator.generate(
        filename="logs/access.log",
        num_entries=1000,
        num_ips=10,
        time_interval=36
    )

    generator.generate(
        filename="logs/large_access.log",
        num_entries=100000,
        num_ips=50,
        time_interval=10
    )

    generator.generate(
        filename="logs/custom.log",
        num_entries=500,
        num_ips=20,
        base_time=datetime(2024, 6, 1, 0, 0, 0),
        time_interval=60
    )


def generate_sample_logs(
    filename: str = "access.log",
    num_entries: int = 100
) -> None:
    """
    Generate realistic Apache combined format logs.
    
    Maintains backwards compatibility with original API.
    Internally uses refactored code.
    """
    generator = LogGenerator()
    generator.generate(filename=filename, num_entries=num_entries)


if __name__ == "__main__":
    main()
