import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime
import os

file_path = "/home/cph/udan/soh/data/FFFFFFFF6F00470002FFFFFF51344C48_union.csv"
output_dir = "/home/cph/udan/DOD/result"
image_dir = "/home/cph/udan/DOD/jpg"

# 确保输出目录存在
os.makedirs(output_dir, exist_ok=True)
os.makedirs(image_dir, exist_ok=True)

def process_battery_data():
    # 读取并预处理数据
    print("正在读取电池数据...")
    df = pd.read_csv(file_path)
    df = df[['server_time', 'tc', 'sys_status', 'soc']]
    df = df[df['sys_status'] == 1].copy()  #
    
    # 转换时间列并排序
    df['server_time'] = pd.to_datetime(df['server_time'])
    df.sort_values('server_time', inplace=True)
    df.reset_index(drop=True, inplace=True)
    
    print(f"预处理后的数据行数: {len(df)}")
    print("\n数据样例:")
    print(df.head())
    
    # 识别充电片段
    print("\n识别充电片段中...")
    charging_segments = identify_charging_segments(df)
    
    # 统计每个充电片段的初始SOC
    print("\n统计充电片段初始SOC中...")
    segment_info = []
    
    for idx, (start, end) in enumerate(charging_segments):
        initial_soc = df.loc[start, 'soc']
        start_time = df.loc[start, 'server_time']
        end_time = df.loc[end, 'server_time']
        soc_change = df.loc[end, 'soc'] - initial_soc
        
        segment_info.append({
            'segment_id': idx + 1,
            'start_time': start_time,
            'end_time': end_time,
            'initial_soc': initial_soc,
            'final_soc': df.loc[end, 'soc'],
            'soc_change': soc_change,
            'DOD':100-initial_soc
        })
    
    # 创建结果DataFrame
    result_df = pd.DataFrame(segment_info)
    
    # 过滤掉soc_change不大20的片段
    filtered_df = result_df[result_df['soc_change'] > 20].copy()
    print(f"过滤后（soc_change > 20）的片段数量: {len(filtered_df)} 行")
    
    # 保存结果到CSV
    output_file = os.path.join(output_dir, 'charging_segments_soc.csv')
    filtered_df.to_csv(output_file, index=False)
    print(f"\n充电片段信息已保存至: {output_file}")
    
    

def identify_charging_segments(df):
    """识别充电片段，基于SOC上升和时间连续性"""
    # 计算SOC变化
    df['soc_diff'] = df['soc'].diff()
    
    # 标记可能的充电状态（SOC上升）
    df['is_charging'] = df['soc_diff'] >= 0
    
    # 识别充电片段的开始和结束索引
    charging_segments = []
    in_segment = False
    segment_start = 0
    
    for i in range(1, len(df)):
        # 检查时间间隔（超过2小时视为新的充电片段）
        time_diff = (df.loc[i, 'server_time'] - df.loc[i-1, 'server_time']).total_seconds() / 3600
        
        # 开始新的充电片段
        if not in_segment and df.loc[i, 'is_charging']:
            segment_start = i
            in_segment = True
        
        # 结束当前充电片段
        elif in_segment and (not df.loc[i, 'is_charging'] or time_diff > 2.0):
            # 只有当片段长度超过50个数据点时才保留
            if i - segment_start > 50:
                charging_segments.append((segment_start, i-1))
            in_segment = False
    
    # 处理最后一个充电片段
    if in_segment and (len(df) - segment_start > 5):
        charging_segments.append((segment_start, len(df)-1))
    
    print(f"共识别到 {len(charging_segments)} 个充电片段")
    return charging_segments




if __name__ == "__main__":
    process_battery_data()