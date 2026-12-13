from datetime import datetime

def get_current_time():
    """Returns the current time formatted as 'HH:MM:SS.mmm'."""
    return datetime.now().strftime('%H:%M:%S.%f')[:-3]
def get_current_time_ymdhms():
    """Returns the current time formatted as 'HH:MM:SS.mmm'."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
