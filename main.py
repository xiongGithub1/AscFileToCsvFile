# 转csv


import cantools
import pandas as pd
from pandas import DataFrame
import os
from pathlib import Path
import concurrent.futures
import asyncio
from functools import partial
import re
import csv

AllSignal = True


def get_files(path, recursive=True, file_types=None):
    """
    获取目录下所有文件路径
    :param path: 目标目录路径
    :param recursive: 是否递归子目录，默认True
    :param file_types: 筛选的文件扩展名列表，如['.txt', '.pdf']
    :return: 文件绝对路径列表
    """
    path = Path(path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"目录不存在: {path}")

    file_list = []

    if recursive:
        # 递归遍历所有子目录
        for root, _, files in os.walk(path):
            for f in files:
                full_path = Path(root) / f
                if _check_file_type(full_path, file_types):
                    file_list.append(str(full_path))
    else:
        # 仅当前目录
        for item in path.iterdir():
            if item.is_file() and _check_file_type(item, file_types):
                file_list.append(str(item))

    return sorted(file_list)  # 按字母顺序排序


def _check_file_type(file_path, file_types):
    """检查文件类型是否符合要求"""
    if not file_types:
        return True
    return file_path.suffix.lower() in {ext.lower() for ext in file_types}


# CAN FD 的 DLC 到数据长度映射表（根据用户说明，实际数据长度由ASC中的字段显式定义）
def canfd_dlc_to_length(dlc_hex: str, data_length_hex: str) -> int:
    # 如果ASC中明确给出数据长度（如字段值为64），则优先使用
    if data_length_hex:
        return int(data_length_hex, 16)
    # 否则使用标准CAN FD DLC映射
    dlc = int(dlc_hex, 16)
    canfd_dlc_map = {
        9: 12, 10: 16, 11: 20, 12: 24, 13: 32, 14: 48, 15: 64
    }
    return canfd_dlc_map.get(dlc, dlc)

    # def asc_dbc_to_csv(asc_path: str, dbc_path: str, csv_path: str):
    #     try:
    #         # 加载 DBC 文件
    #         db = cantools.database.load_file(dbc_path, encoding='gbk')
    #         parsed_data = []
    #
    #         with open(asc_path, 'r') as f:
    #             for line_num, line in enumerate(f, 1):
    #                 line = line.strip()
    #                 if not line or line.startswith(';'):
    #                     continue
    #
    #                 parts = line.split()
    #                 # 检查字段数量是否足够
    #                 if len(parts) < 11:
    #                     print(f"行 {line_num} 字段不足，跳过")
    #                     continue
    #                 if parts[1] == "CANFD":
    #                     try:
    #                         # 解析关键字段
    #                         timestamp = float(parts[0])  # 时间戳
    #                         protocol = parts[1]  # 协议类型 (CANFD)
    #                         channel = parts[2]  # 通道号
    #                         can_id = int(parts[3], 16)  # CAN ID（16进制）
    #                         direction = parts[4]  # 传输方向 (Rx)
    #                         dlc_hex = parts[7]  # DLC字段（16进制）
    #                         data_length = int(parts[9])  # 显式数据长度字段（如64）
    #
    #                         # 提取数据字节（从第10个字段开始）
    #                         start_index = 10
    #                         end_index = start_index + data_length
    #                         if len(parts) < end_index:
    #                             print(
    #                                 f"行 {line_num} 数据长度错误，期望 {data_length} 字节，实际 {len(parts) - start_index} 字节")
    #                             continue
    #                         data_hex = parts[start_index:end_index]
    #                         data = bytes.fromhex(''.join(data_hex))
    #                         # 通过 DBC 解码
    #                         msg = db.get_message_by_frame_id(can_id)
    #                         decoded = msg.decode(data, allow_truncated=True)
    #                         # 记录解码后的信号
    #                         for signal_name, value in decoded.items():
    #                             signal = msg.get_signal_by_name(signal_name)
    #                             parsed_data.append({
    #                                 "Timestamp": timestamp,
    #                                 "Protocol": protocol,
    #                                 "Channel": channel,
    #                                 "CAN ID": f"0x{can_id:X}",
    #                                 "Direction": direction,
    #                                 "Message": msg.name,
    #                                 "Signal": signal_name,
    #                                 "Value": value,
    #                                 "Unit": signal.unit or "",
    #                                 "Raw Data": data.hex()
    #                             })
    #                     except KeyError:
    #                         print(f"行 {line_num} 错误: CAN ID 0x{can_id:X} 未在DBC中定义")
    #                     except ValueError as e:
    #                         print(f"行 {line_num} 数据解析失败: {str(e)}")
    #                     except Exception as e:
    #                         print(f"行 {line_num} 未知错误: {str(e)}")
    #                 else:
    #                     try:
    #                         # 解析关键字段
    #                         timestamp = float(parts[0])  # 时间戳
    #                         protocol = "CAN"  # 协议类型 (CAN)、
    #                         channel = parts[1]  # 通道号
    #                         can_id = int(parts[2], 16)  # CAN ID（16进制）
    #                         direction = parts[3]  # 传输方向 (Rx)
    #                         data_length = int(parts[5])  # 显式数据长度字段（如64）
    #
    #                         # 提取数据字节（从第10个字段开始）
    #                         start_index = 6
    #                         end_index = start_index + data_length
    #                         if len(parts) < end_index:
    #                             print(
    #                                 f"行 {line_num} 数据长度错误，期望 {data_length} 字节，实际 {len(parts) - start_index} 字节")
    #                             continue
    #                         data_hex = parts[start_index:end_index]
    #                         data = bytes.fromhex(''.join(data_hex))
    #                         # 通过 DBC 解码
    #                         msg = db.get_message_by_frame_id(can_id)
    #                         decoded = msg.decode(data, allow_truncated=True)
    #                         # 记录解码后的信号
    #                         for signal_name, value in decoded.items():
    #                             signal = msg.get_signal_by_name(signal_name)
    #                             parsed_data.append({
    #                                 "Timestamp": timestamp,
    #                                 "Protocol": protocol,
    #                                 "Channel": channel,
    #                                 "CAN ID": f"0x{can_id:X}",
    #                                 "Direction": direction,
    #                                 "Message": msg.name,
    #                                 "Signal": signal_name,
    #                                 "Value": value,
    #                                 "Unit": signal.unit or "",
    #                                 "Raw Data": data.hex()
    #                             })
    #                     except KeyError:
    #                         print(f"行 {line_num} 错误: CAN ID 0x{can_id:X} 未在DBC中定义")
    #                     except ValueError as e:
    #                         print(f"行 {line_num} 数据解析失败: {str(e)}")
    #                     except Exception as e:
    #                         print(f"行 {line_num} 未知错误: {str(e)}")
    #
    #         # 保存到CSV
    #         if parsed_data:
    #             df = DataFrame(parsed_data)
    #             # 按时间戳排序
    #             df.sort_values(by="Timestamp", inplace=True)
    #             df.to_csv(csv_path, index=False)
    #             print(f"成功导出 {len(df)} 条数据至 {csv_path}")
    #
    #             # 成功导出后删除ASC文件
    #             # try:
    #             #     os.remove(asc_path)
    #             #     print(f"已删除源文件: {asc_path}")
    #             # except Exception as e:
    #             #     print(f"删除源文件失败: {str(e)}")
    #         else:
    #             print("无有效数据可导出")
    #     except Exception as e:
    #         print(f"全局错误: {str(e)}")


def asc_dbc_to_csv1(asc_path: str, dbc_path: str, csv_path: str):
    try:
        # 加载 DBC 文件
        db = cantools.database.load_file(dbc_path, encoding='gbk')

        # 收集所有可能的信号名称，用于CSV表头
        all_signals = set()

        # 第一次扫描：收集所有信号名称
        with open(asc_path, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith(';'):
                    continue

                parts = line.split()
                if len(parts) < 11:
                    continue

                try:
                    if parts[1] == "CANFD":
                        can_id = int(parts[3], 16)
                    else:
                        can_id = int(parts[2], 16)

                    msg = db.get_message_by_frame_id(can_id)
                    for signal in msg.signals:
                        all_signals.add(signal.name)

                except:
                    continue

        # 准备CSV文件
        with open(csv_path, 'w', newline='') as csvfile:
            # 定义CSV表头

            fieldnames = ['Timestamp'] + sorted(all_signals)
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            # 第二次扫描：解析并写入数据
            with open(asc_path, 'r') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line or line.startswith(';'):
                        continue

                    parts = line.split()
                    if len(parts) < 11:
                        print(f"行 {line_num} 字段不足，跳过")
                        continue

                    try:
                        if parts[1] == "CANFD":
                            # 解析CANFD格式
                            timestamp = float(parts[0])
                            can_id = int(parts[3], 16)
                            direction = parts[4]
                            data_length = int(parts[9])
                            start_index = 10
                        else:
                            # 解析CAN格式
                            timestamp = float(parts[0])
                            can_id = int(parts[2], 16)
                            direction = parts[3]
                            data_length = int(parts[5])
                            start_index = 6

                        # 检查数据长度
                        end_index = start_index + data_length
                        if len(parts) < end_index:
                            print(f"行 {line_num} 数据长度错误，跳过")
                            continue

                        # 提取数据
                        data_hex = parts[start_index:end_index]
                        data = bytes.fromhex(''.join(data_hex))
                        # print("data ", data)
                        # 通过DBC解码
                        msg = db.get_message_by_frame_id(can_id)
                        # print("msg ", msg)
                        decoded = msg.decode(data, allow_truncated=True)
                        # print("decoded ", decoded)
                        # 准备行数据
                        row_data = {'Timestamp': timestamp}

                        # 初始化所有信号为None
                        for signal in all_signals:
                            row_data[signal] = None

                        # 填充解码后的信号值
                        for signal_name, value in decoded.items():
                            # print('signal name   value', signal_name, value)
                            row_data[signal_name] = value

                        # 写入CSV
                        writer.writerow(row_data)

                    except KeyError:
                        print(f"行 {line_num} 错误: CAN ID 0x{can_id:X} 未在DBC中定义")
                    except ValueError as e:
                        print(f"行 {line_num} 数据解析失败: {str(e)}")
                    except Exception as e:
                        print(f"行 {line_num} 未知错误: {str(e)}")

        print(f"成功导出数据至 {csv_path}")

    except Exception as e:
        print(f"全局错误: {str(e)}")


def asc_dbc_to_csv(asc_path: str, dbc_path: str, csv_path: str, signal_name_list):
    try:
        # 加载 DBC 文件
        db = cantools.database.load_file(dbc_path, encoding='gbk')

        # 使用传入的信号名称列表
        all_signals = sorted(set(signal_name_list))

        # 准备CSV文件
        with open(csv_path, 'w', newline='') as csvfile:
            # 定义CSV表头
            fieldnames = ['Timestamp'] + all_signals
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            # 解析并写入数据
            with open(asc_path, 'r') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line or line.startswith(';'):
                        continue

                    parts = line.split()
                    if len(parts) < 11:
                        print(f"行 {line_num} 字段不足，跳过")
                        continue

                    try:
                        if parts[1] == "CANFD":
                            # 解析CANFD格式
                            timestamp = float(parts[0])
                            can_id = int(parts[3], 16)
                            direction = parts[4]
                            data_length = int(parts[9])
                            start_index = 10
                        else:
                            # 解析CAN格式
                            timestamp = float(parts[0])
                            can_id = int(parts[2], 16)
                            direction = parts[3]
                            data_length = int(parts[5])
                            start_index = 6

                        # 检查数据长度
                        end_index = start_index + data_length
                        if len(parts) < end_index:
                            print(f"行 {line_num} 数据长度错误，跳过")
                            continue

                        # 提取数据
                        data_hex = parts[start_index:end_index]
                        data = bytes.fromhex(''.join(data_hex))

                        # 通过DBC解码
                        msg = db.get_message_by_frame_id(can_id)
                        decoded = msg.decode(data, allow_truncated=True)

                        # 准备行数据
                        row_data = {'Timestamp': timestamp}

                        # 初始化所有信号为None
                        for signal in all_signals:
                            row_data[signal] = None

                        # 填充解码后的信号值
                        for signal_name, value in decoded.items():
                            if signal_name in all_signals:  # 只填充指定的信号
                                row_data[signal_name] = value

                        # 写入CSV
                        writer.writerow(row_data)

                    except KeyError:
                        print(f"行 {line_num} 错误: CAN ID 0x{can_id:X} 未在DBC中定义")
                    except ValueError as e:
                        print(f"行 {line_num} 数据解析失败: {str(e)}")
                    except Exception as e:
                        print(f"行 {line_num} 未知错误: {str(e)}")

        print(f"成功导出数据至 {csv_path}")

    except Exception as e:
        print(f"全局错误: {str(e)}")


def extract_name_os(path):
    """使用os.path提取文件名"""
    filename = os.path.basename(path)  # 获取带扩展名的文件名
    name_without_ext = os.path.splitext(filename)[0]  # 去除扩展名
    return name_without_ext


def validate_dbc(dbc_path):
    try:
        cantools.database.load_file(dbc_path, encoding='gbk')
        print("DBC 文件合法")
    except Exception as e:
        print(f"DBC 文件错误: {e}")


async def async_processor(file_path, dbc_path, semaphore):
    """异步文件处理器（带信号量限流）"""
    async with semaphore:
        loop = asyncio.get_event_loop()
        try:
            # 使用线程池执行IO密集型任务
            await loop.run_in_executor(
                None,
                partial(process_single_file, file_path, dbc_path)
            )
            print(f"✅ 完成处理：{file_path}")
        except Exception as e:
            print(f"❌ 处理失败：{file_path}\n错误信息：{str(e)}")
            log_error(file_path, str(e))


def process_single_file(file_path, dbc_path):
    """同步处理单个文件（线程安全）"""
    # 预处理文件
    with open(file_path, 'r+', encoding='utf-8') as f:
        lines = f.readlines()
        f.seek(0)
        f.truncate()

        # 执行预处理逻辑
        if len(lines) >= 4 and lines[1].strip() == "base hex timestamps absolute":
            processed = lines[3:-1]
        else:
            processed = lines

        f.writelines(processed)

    # 生成中间文件路径
    file_name = extract_name_os(file_path)
    csv_temp = f"ascTocsv/{file_name}.csv"
    # csv_final = f"dbcdata/{file_name}_out.csv"
    print(f"{file_path}start .asc file to .csv file")
    # 转换处理
    if AllSignal == False:
        asc_dbc_to_csv(file_path, dbc_path, csv_temp, signalNameList)
    else:
        asc_dbc_to_csv1(file_path, dbc_path, csv_temp)
    # CSV优化
    print(f"{file_path} .csv file format")
    # optimize_csv_format(csv_temp, csv_final)


def optimize_csv_format(src, dst):
    """CSV格式优化（同步）"""
    try:
        # 读取原始数据
        df = pd.read_csv(src)
        print("读取成功")

        # 处理特殊字符
        df['CAN ID'] = df['CAN ID'].str.replace('0x', 'ID_')

        # 按CAN ID分组处理
        for can_id, group in df.groupby('CAN ID'):
            # 获取该CAN ID下的所有唯一信号名
            signals = group['Signal'].unique()

            # 创建新的DataFrame用于存储转换后的数据
            result_df = pd.DataFrame(columns=['Timestamp'] + list(signals))

            # 获取所有唯一时间戳并按升序排序
            timestamps = sorted(group['Timestamp'].unique())

            # 填充结果DataFrame
            for ts in timestamps:
                # 获取当前时间戳的所有数据
                ts_data = group[group['Timestamp'] == ts]

                # 创建一行数据
                row_data = {'Timestamp': ts}

                # 填充每个信号的值
                for signal in signals:
                    signal_data = ts_data[ts_data['Signal'] == signal]
                    if not signal_data.empty:
                        row_data[signal] = signal_data['Value'].values[0]
                    else:
                        row_data[signal] = None  # 或填充默认值

                # 将行数据添加到结果DataFrame
                result_df = result_df.append(row_data, ignore_index=True)

            # 创建输出文件名
            output_file = dst.replace('.csv', f'_{can_id}.csv')

            # 保存结果
            result_df.to_csv(output_file, index=False)
            print(f"已保存 {can_id} 数据到 {output_file}")

    except Exception as e:
        print(f"优化CSV格式时出错: {str(e)}")


def log_error(file_path, error_msg):
    """错误日志记录"""
    error_dir = "processing_errors"
    os.makedirs(error_dir, exist_ok=True)

    error_file = os.path.join(error_dir, f"{extract_name_os(file_path)}.log")
    with open(error_file, 'w') as f:
        f.write(f"Error processing {file_path}:\n{error_msg}")


def merge_can_data(input_dir, output_file, master_id, columns_config):
    """
    精准列合并版（使用CSV格式）
    :param input_dir: 输入目录路径
    :param output_file: 输出文件路径
    :param master_id: 主表CAN ID（如"ID_1C2"）
    :param columns_config: 需提取的{CAN ID: [列名]}字典
    """
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    error_log = []
    merged_data = []

    # 查找主表文件
    master_file = None
    for file in Path(input_dir).glob(f'*{master_id}.csv'):
        master_file = file
        break

    if not master_file:
        raise FileNotFoundError(f"未找到主表文件 {master_id}")

    try:
        # 读取主表数据
        print(f"处理主表文件: {master_file.name}")
        main_df = pd.read_csv(master_file)

        # 筛选主表列
        main_cols = columns_config.get(master_id, [])
        if not main_cols:
            raise ValueError(f"主表 {master_id} 未在columns_config中配置列")

        main_df = main_df[['Timestamp'] + main_cols]
        merged_data.append(main_df)

        # 合并其他CAN ID的数据
        for can_id, columns in columns_config.items():
            if can_id == master_id:
                continue

            # 查找对应的CSV文件
            can_file = None
            for file in Path(input_dir).glob(f'*{can_id}.csv'):
                can_file = file
                break

            if not can_file:
                print(f"警告: 未找到 {can_id} 的文件")
                continue

            try:
                # 读取并筛选列
                df = pd.read_csv(can_file)
                df = df[['Timestamp'] + columns]

                # 添加CAN ID后缀到列名
                df = df.rename(columns={col: f"{col}_{can_id}" for col in columns})
                merged_data.append(df)

            except Exception as e:
                msg = f"文件 {can_file.name} 读取失败: {str(e)}"
                error_log.append({'file': can_file.name, 'error': msg})
                print(f"  ! {msg}")

        # 合并所有数据（基于Timestamp）
        final_df = merged_data[0]
        for df in merged_data[1:]:
            final_df = pd.merge(final_df, df, on='Timestamp', how='left')

        # 保存合并结果
        final_df.to_csv(output_file, index=False)
        print(f"成功合并 {len(final_df.columns)} 列，行数: {len(final_df)}")

    except Exception as e:
        msg = f"合并失败: {str(e)}"
        print(f"  !! {msg}")
        error_log.append({'file': 'MASTER', 'error': msg})
    finally:
        # 错误日志处理
        if error_log:
            error_csv = Path(output_file).with_name("merge_errors.csv")
            pd.DataFrame(error_log).to_csv(error_csv, index=False)
            print(f"\n错误日志已保存至: {error_csv}")


async def main_async(asc_files, dbc_path, max_workers=4):
    # 从asc到out.csv文件处理流程
    semaphore = asyncio.Semaphore(max_workers)
    tasks = [async_processor(fp, dbc_path, semaphore) for fp in asc_files]
    await asyncio.gather(*tasks)

    # 新增合并流程
    # if asc_files:  # 仅在成功处理文件时执行
    #     merge_can_data(
    #         input_dir="dbcdata",
    #         output_file="merged_results/2025_5_30.csv",
    #         master_id="ID_102",
    #         columns_config={
    #             "ID_102": ["speed1", "speed2", "speed3", "speed4", "weiyi_dutycycle",
    #                        "e_velocity", "duty1", "duty2","duty3","duty4","preiod1","preiod2","preiod3","preiod4"],
    #             # "ID_1D2": ["EspVehSpdIB"],
    #         }
    #     )


def separate_can_fd_and_can(input_file, canfd_output_file, can_output_file):
    # 正则表达式匹配时间戳和报文类型
    pattern = r'^(\d+\.\d+)\s+(CANFD\s+1|2)\s+(\d+)\s+([RT]x)\s+(.*)'

    with open(input_file, 'r') as infile, \
            open(canfd_output_file, 'w') as canfd_out, \
            open(can_output_file, 'w') as can_out:

        for line in infile:
            line = line.strip()
            if not line:
                continue

            match = re.match(pattern, line)
            if match:
                timestamp = match.group(1)
                protocol = match.group(2)
                can_id = match.group(3)
                direction = match.group(4)
                data = match.group(5)

                # 处理CAN FD报文
                if protocol == "CANFD 1":
                    # 提取CAN FD特有的字段
                    fd_fields = data.split()
                    if len(fd_fields) >= 3:
                        fd_flags = fd_fields[0]  # 1
                        fd_dlc = fd_fields[1]  # 0
                        fd_format = fd_fields[2]  # d
                        fd_data = ' '.join(fd_fields[3:])

                        output_line = f"{timestamp} CANFD 1 {can_id} {direction} {fd_flags} {fd_dlc} {fd_format} {fd_data}\n"
                        canfd_out.write(output_line)

                # 处理CAN报文
                elif protocol == "2":
                    # 提取CAN数据
                    can_fields = data.split()
                    if len(can_fields) >= 2:
                        can_format = can_fields[0]  # d
                        can_dlc = can_fields[1]  # 8
                        can_data = ' '.join(can_fields[2:])

                        output_line = f"{timestamp} 2 {can_id} {direction} {can_format} {can_dlc} {can_data}\n"
                        can_out.write(output_line)


def extract_filename(filepath):
    """
    从完整文件路径中提取文件名（不带扩展名）
    """
    full_filename = os.path.basename(filepath)
    filename_without_ext = os.path.splitext(full_filename)[0]
    return filename_without_ext


from canmatrix import convert

if __name__ == '__main__':
    # # 初始化环境
    os.makedirs("ascTocsv", exist_ok=True)
    os.makedirs("dbcdata", exist_ok=True)
    os.makedirs("merged_results", exist_ok=True)

    # 获取文件列表
    asc_files = get_files("ascFiles", recursive=False, file_types=['.asc'])
    dbc_path = "dbcFiles/SL_V10_20230601.dbc"

    # 自己选定的signal name
    if AllSignal == False:
        signalNameList = ["EspLatAccel", "EspLgtAccel", "EspVehSpd", "VcuReWhlActTo"]

    # 配置并发参数
    MAX_WORKERS = min(3, os.cpu_count())

    # 创建事件循环（Python 3.6兼容方式）
    loop = asyncio.get_event_loop()
    try:
        # 执行异步任务
        loop.run_until_complete(
            main_async(asc_files, dbc_path, MAX_WORKERS)
        )
    finally:
        loop.close()
# convert.convert(dbc_path, 'format.xlsx')
