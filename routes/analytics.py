"""
Analytics and Reporting module - handles data analysis and reports
"""
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from db.database import db, file_db
from utils import format_size, time_ago


class AnalyticsHandler:
    """Handles analytics and reporting"""
    
    def __init__(self):
        pass
    
    def get_upload_trends(self, days: int = 30) -> Dict[str, Any]:
        """Get upload trends over time"""
        trends = db.execute(
            """SELECT DATE(created_at) as date, COUNT(*) as count, SUM(file_size) as total_size
               FROM files 
               WHERE created_at >= DATE('now', ?)
               GROUP BY DATE(created_at)
               ORDER BY date""",
            (f'-{days} days',)
        )
        
        return {
            'trends': [dict(t) for t in trends],
            'period': f'{days} days'
        }
    
    def get_download_trends(self, days: int = 30) -> Dict[str, Any]:
        """Get download trends over time"""
        trends = db.execute(
            """SELECT DATE(downloaded_at) as date, COUNT(*) as count
               FROM download_logs 
               WHERE downloaded_at >= DATE('now', ?)
               GROUP BY DATE(downloaded_at)
               ORDER BY date""",
            (f'-{days} days',)
        )
        
        return {
            'trends': [dict(t) for t in trends],
            'period': f'{days} days'
        }
    
    def get_user_activity_trends(self, days: int = 30) -> Dict[str, Any]:
        """Get user activity trends"""
        trends = db.execute(
            """SELECT DATE(created_at) as date, COUNT(DISTINCT user_id) as active_users
               FROM activity_logs 
               WHERE created_at >= DATE('now', ?)
               GROUP BY DATE(created_at)
               ORDER BY date""",
            (f'-{days} days',)
        )
        
        return {
            'trends': [dict(t) for t in trends],
            'period': f'{days} days'
        }
    
    def get_file_type_distribution(self) -> Dict[str, Any]:
        """Get file type distribution"""
        distribution = db.execute(
            """SELECT file_extension, COUNT(*) as count, SUM(file_size) as total_size
               FROM files 
               GROUP BY file_extension
               ORDER BY count DESC"""
        )
        
        total_files = sum(d['count'] for d in distribution)
        
        result = []
        for d in distribution:
            result.append({
                'extension': d['file_extension'] or 'unknown',
                'count': d['count'],
                'total_size': d['total_size'],
                'percentage': round((d['count'] / total_files * 100) if total_files > 0 else 0, 2)
            })
        
        return {
            'distribution': result,
            'total_files': total_files
        }
    
    def get_top_uploaders(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top uploaders"""
        uploaders = db.execute(
            """SELECT u.id, u.username, COUNT(f.id) as file_count, SUM(f.file_size) as total_size
               FROM users u
               JOIN files f ON u.id = f.user_id
               GROUP BY u.id
               ORDER BY file_count DESC
               LIMIT ?""",
            (limit,)
        )
        
        return [dict(u) for u in uploaders]
    
    def get_top_downloaded_files(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most downloaded files"""
        files = db.execute(
            """SELECT f.*, u.username
               FROM files f
               LEFT JOIN users u ON f.user_id = u.id
               ORDER BY f.download_count DESC
               LIMIT ?""",
            (limit,)
        )
        
        return [dict(f) for f in files]
    
    def get_storage_usage_over_time(self, days: int = 30) -> Dict[str, Any]:
        """Get storage usage over time"""
        # This is an approximation based on file creation dates
        usage = db.execute(
            """SELECT DATE(created_at) as date, SUM(file_size) as daily_size
               FROM files 
               WHERE created_at >= DATE('now', ?)
               GROUP BY DATE(created_at)
               ORDER BY date""",
            (f'-{days} days',)
        )
        
        # Calculate cumulative storage
        cumulative = []
        total = 0
        for u in usage:
            total += u['daily_size']
            cumulative.append({
                'date': u['date'],
                'daily_size': u['daily_size'],
                'cumulative_size': total
            })
        
        return {
            'usage': cumulative,
            'period': f'{days} days',
            'current_total': total
        }
    
    def get_hourly_activity(self) -> Dict[str, Any]:
        """Get activity by hour of day"""
        activity = db.execute(
            """SELECT CAST(strftime('%H', created_at) AS INTEGER) as hour, COUNT(*) as count
               FROM activity_logs
               GROUP BY hour
               ORDER BY hour"""
        )
        
        # Fill in missing hours
        hourly = {i: 0 for i in range(24)}
        for a in activity:
            hourly[a['hour']] = a['count']
        
        return {
            'hourly': [{'hour': h, 'count': c} for h, c in hourly.items()]
        }
    
    def get_daily_activity(self, days: int = 7) -> Dict[str, Any]:
        """Get activity by day of week"""
        activity = db.execute(
            """SELECT CAST(strftime('%w', created_at) AS INTEGER) as day, COUNT(*) as count
               FROM activity_logs
               WHERE created_at >= DATE('now', ?)
               GROUP BY day
               ORDER BY day""",
            (f'-{days} days',)
        )
        
        # Fill in missing days
        daily = {i: 0 for i in range(7)}
        for a in activity:
            daily[a['day']] = a['count']
        
        day_names = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        
        return {
            'daily': [{'day': day_names[d], 'count': c} for d, c in daily.items()]
        }
    
    def generate_report(self, report_type: str = 'summary') -> Dict[str, Any]:
        """Generate comprehensive report"""
        if report_type == 'summary':
            return self._generate_summary_report()
        elif report_type == 'detailed':
            return self._generate_detailed_report()
        elif report_type == 'user':
            return self._generate_user_report()
        else:
            return {'error': 'Invalid report type'}
    
    def _generate_summary_report(self) -> Dict[str, Any]:
        """Generate summary report"""
        # File statistics
        file_stats = file_db.get_file_stats()
        
        # User statistics
        total_users = db.execute_one("SELECT COUNT(*) as count FROM users")['count']
        active_users = db.execute_one("SELECT COUNT(*) as count FROM users WHERE is_active = 1")['count']
        
        # Activity statistics
        total_activities = db.execute_one("SELECT COUNT(*) as count FROM activity_logs")['count']
        today_activities = db.execute_one(
            "SELECT COUNT(*) as count FROM activity_logs WHERE DATE(created_at) = DATE('now')"
        )['count']
        
        # Top file types
        file_types = self.get_file_type_distribution()
        
        return {
            'generated_at': datetime.now().isoformat(),
            'summary': {
                'files': file_stats,
                'users': {
                    'total': total_users,
                    'active': active_users
                },
                'activities': {
                    'total': total_activities,
                    'today': today_activities
                },
                'top_file_types': file_types['distribution'][:5]
            }
        }
    
    def _generate_detailed_report(self) -> Dict[str, Any]:
        """Generate detailed report"""
        summary = self._generate_summary_report()
        
        # Add detailed data
        summary['details'] = {
            'upload_trends': self.get_upload_trends(30),
            'download_trends': self.get_download_trends(30),
            'top_uploaders': self.get_top_uploaders(10),
            'top_downloaded_files': self.get_top_downloaded_files(10),
            'hourly_activity': self.get_hourly_activity(),
            'daily_activity': self.get_daily_activity(7)
        }
        
        return summary
    
    def _generate_user_report(self) -> Dict[str, Any]:
        """Generate user-focused report"""
        users = db.execute(
            """SELECT u.id, u.username, u.email, u.role, u.created_at, u.last_login,
                      COUNT(f.id) as file_count, COALESCE(SUM(f.file_size), 0) as total_size
               FROM users u
               LEFT JOIN files f ON u.id = f.user_id
               GROUP BY u.id
               ORDER BY file_count DESC"""
        )
        
        return {
            'generated_at': datetime.now().isoformat(),
            'users': [dict(u) for u in users]
        }
    
    def get_growth_metrics(self, days: int = 30) -> Dict[str, Any]:
        """Get growth metrics"""
        period_start = (datetime.now() - timedelta(days=days)).isoformat()
        
        # New users
        new_users = db.execute_one(
            "SELECT COUNT(*) as count FROM users WHERE created_at >= ?",
            (period_start,)
        )['count']
        
        # New files
        new_files = db.execute_one(
            "SELECT COUNT(*) as count FROM files WHERE created_at >= ?",
            (period_start,)
        )['count']
        
        # Total downloads
        total_downloads = db.execute_one(
            "SELECT COUNT(*) as count FROM download_logs WHERE downloaded_at >= ?",
            (period_start,)
        )['count']
        
        # Storage growth
        storage_growth = db.execute_one(
            "SELECT COALESCE(SUM(file_size), 0) as total FROM files WHERE created_at >= ?",
            (period_start,)
        )['total']
        
        return {
            'period': f'{days} days',
            'new_users': new_users,
            'new_files': new_files,
            'total_downloads': total_downloads,
            'storage_growth': storage_growth,
            'storage_growth_formatted': format_size(storage_growth)
        }


# Singleton instance
analytics_handler = AnalyticsHandler()
