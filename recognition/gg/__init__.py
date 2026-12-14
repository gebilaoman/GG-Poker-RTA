from typing import Any

# 延迟导入，避免导入链循环冲突
# 原始代码: from gg.factory import ImageComparatorFactory
# 原始代码: from gg.models import ComparisonResult

def _get_comparator():
    from recognition.gg.factory import ImageComparatorFactory
    return ImageComparatorFactory.get_instance()

def compare_images(image1_path: str, image2_path: str, trace_id: str = None) -> bool:
    """
    比较两张图片是否不同

    Args:
        image1_path: 第一张图片路径
        image2_path: 第二张图片路径
        trace_id: 用于隔离不同捕获会话的ID

    Returns:
        bool: 是否为新的图片
    """
    comparator = _get_comparator()
    return comparator.is_new_image(image1_path, image2_path, trace_id)

def compare_images_direct(image1: Any, image2: Any, trace_id: str, return_details: bool = False) -> Any:
    """
    比较两张图片是否不同

    Args:
        image1: 第一张图片
        image2: 第二张图片
        trace_id: 用于隔离不同捕获会话的ID
        return_details: 是否返回详细比较信息

    Returns:
        bool 或 Tuple[bool, dict]: 是否为新的图片, 如果 return_details=True 则还返回详细比较信息
    """
    comparator = _get_comparator()

    if return_details:
        results = comparator.compare_images_direct(image1, image2, trace_id)
        is_different = any(result.is_different for result in results)

        # 构建详细的比较信息
        details = {}
        for result in results:
            region_info = {}
            if result.details:
                region_info["details"] = result.details
            region_info["is_different"] = result.is_different
            region_info["reason"] = result.reason
            region_info["should_save_image"] = result.should_save_image
            details[result.region_type.value] = region_info

        return is_different, details
    else:
        return comparator.is_new_image_direct(image1, image2, trace_id)

def get_comparison_details(image1_path: str, image2_path: str) -> list:
    """
    获取两张图片的比较详情
    
    Args:
        image1_path: 第一张图片路径
        image2_path: 第二张图片路径
        
    Returns:
        list: 比较结果列表
    """
    comparator = _get_comparator()
    return comparator.compare_images(image1_path, image2_path)

__all__ = ['compare_images', 'compare_images_direct', 'get_comparison_details']
