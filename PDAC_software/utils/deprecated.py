import functools
import warnings

def deprecated(reason, version=None):
    """
    装饰器：标记函数为弃用。
    
    参数:
        reason (str): 弃用原因或替代方案
        version (str, optional): 计划移除的版本号
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            message = f"{func.__name__} is deprecated"
            if version:
                message += f" and will be removed in version {version}"
            message += f". {reason}"
            warnings.warn(message, DeprecationWarning, stacklevel=2)
            return func(*args, **kwargs)
        return wrapper
    return decorator

# # 使用示例
# @deprecated("Use new_function() instead.", version="2.0")
# def old_function(x):
#     return x * 2