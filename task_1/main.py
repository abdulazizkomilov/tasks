from pathlib import Path

from log_analyzer import LogAnalyzerService


def main():
    """Demo usage"""
    import sys

    log_file = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("logs/access.log")
    
    if not log_file.exists():
        print(f"❌ File not found: {log_file}")
        return
    
    print(f"📊 Analyzing log file: {log_file}")
    print("-" * 60)
    
    service = LogAnalyzerService(log_file)
    stats = service.analyze()

    print(f"\n📈 ANALYSIS RESULTS")
    print(f"{'='*60}")
    print(f"Total lines processed: {stats['total_lines_processed']:,}")
    print(f"Parse errors: {stats['parse_errors']} ({stats['error_rate']})")
    print(f"Unique IPs: {stats['unique_ips']:,}")
    
    print(f"\n🔝 TOP 10 ENDPOINTS:")
    print(f"{'-'*60}")
    for endpoint, count in stats['top_endpoints']:
        percentage = (count / stats['total_lines_processed']) * 100
        print(f"  {endpoint:<40} {count:>8,} ({percentage:>5.2f}%)")
    
    print(f"\n⏰ REQUESTS PER HOUR:")
    print(f"{'-'*60}")
    for hour, count in list(stats['hourly_requests'].items())[:24]:
        print(f"  {hour}: {count:>6,} requests")
    
    if len(stats['hourly_requests']) > 24:
        print(f"  ... and {len(stats['hourly_requests']) - 24} more hours")


if __name__ == "__main__":
    main()
