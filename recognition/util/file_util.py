import csv
import json
import os


# 写入 JSON 文件
def write_json(data, filename):
    with open(filename, 'w') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# 写入CSV文件
def write_csv(data, filename, headers):
    with open(filename, mode='a+', newline='') as f:
        writer = csv.writer(f)

        # 写入表头（如果文件为空或新文件时）
        if f.tell() == 0 and headers:
            writer.writerow(headers)
        # if os.stat(filename).st_size == 0:  # 文件为空则写入标题行
        #     writer.writerow(headers)
        writer.writerows(data)


# 读取 CSV 文件
def read_csv(filename):
    data = []
    with open(filename, 'r') as f:
        reader = csv.reader(f)
        for row in reader:
            data.append(row)
    return data


# 读取 JSON 文件
def read_json(filename):
    with open(filename, 'r') as f:
        data = json.load(f)
    return data


# 读取 文本 文件
def read_md(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        content = file.read()
    return content


def log_to_file(file_path, data):
    if file_path:
        try:
            # 以追加模式打开文件
            with open(file_path, 'a', encoding='utf-8') as file:
                file.write(data)
                file.write('\n')  # 可选：在每次追加后换行
            # print("数据追加成功！")
        except Exception as e:
            print(f"写入文件时出现错误: {e}")
    else:
        pass


def rename_directory_with_parent_creation(cropped_dir, game_id, poker_game_name):
    """
    Rename a directory, creating parent directories if they do not exist.

    Parameters:
    cropped_dir (str): The original directory path.
    game_id (int): The new game ID to replace the poker game name.
    poker_game_name (str): The poker game name to be replaced in the path.
    """
    # 生成新的输出目录路径
    new_output_dir = cropped_dir.replace(poker_game_name, f'{game_id}')

    # 获取新路径的父级目录
    parent_dir = os.path.dirname(new_output_dir)

    # 创建父级目录（如果不存在）
    os.makedirs(parent_dir, exist_ok=True)

    # 重命名目录
    os.rename(cropped_dir, new_output_dir)

    print(f"Directory renamed from {cropped_dir} to {new_output_dir}")
    return new_output_dir


# 示例使用
