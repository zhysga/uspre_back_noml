import sys # 导入sys模块
sys.stdout.reconfigure(encoding='utf-8') # 设置标准输出编码为utf-8

import backtrader as bt
import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
import os
warnings.filterwarnings('ignore')

from surge import *
from getstock import *
from run_live_scan import *
from run_backtest import *
from validate_strategy_logic import *


def main_menu(input_config):
    """
    主菜单
    """
# while True:
    print(f"\n{'='*60}")
    print("🚀 美股暴涨预测量化策略系统")
    print(f"{'='*60}")
    print("1. 🔴 实盘信号扫描 (生成买入信号CSV)")
    print("2. 📊 历史回测分析")
    print("3. 📄 查看今日买入信号")
    print("4. 🔍 策略逻辑验证")  # 🎯 新增功能
    print("5. ❌ 退出系统")
    print(f"{'='*60}")
    
    # choice = input("请选择功能 (1-5): ").strip()
    choice = input_config
    
    if choice == '1':
        # 实盘信号扫描
        print("\n🔄 开始实盘信号扫描...")
        try:
            signals = run_live_scan()
            
            # 🎯 额外的数据质量检查
            if signals:
                print(f"\n🔍 数据质量检查:")
                for signal in signals:
                    if signal['days_old'] > 3:
                        print(f"⚠️ {signal['symbol']} 数据较旧({signal['days_old']}天)，建议谨慎操作")
                    else:
                        print(f"✅ {signal['symbol']} 数据新鲜度良好")
            
        except Exception as e:
            print(f"❌ 实盘扫描失败: {e}")
            import traceback
            traceback.print_exc()
        
    elif choice == '2':
        # 历史回测
        print("\n📊 开始历史回测...")
        stock_info = get_stock_list_with_names()
        results = []
        
        # 🎯 让用户选择回测股票数量
        print(f"📋 可用股票数量: {len(stock_info)}")
        try:
            # max_stocks = int(input("请输入要回测的股票数量 (默认5): ") or "5")
            max_stocks = 200
            max_stocks = min(max_stocks, len(stock_info))
        except:
            max_stocks = 5
        
        print(f"🎯 将回测前 {max_stocks} 只股票...")
        
        for i, (symbol, name) in enumerate(list(stock_info.items())[:max_stocks]):
            try:
                print(f"\n进度: {i+1}/{max_stocks}")
                result = run_backtest(symbol, name)
                if result:
                    results.append(result)
            except Exception as e:
                print(f"回测 {symbol} 失败: {e}")
                continue
        
        # 汇总回测结果
        if results:
            print("\n" + "="*120)
            print("📈 回测结果汇总:")
            print("="*120)
            
            # 🎯 改进的结果展示
            results_df = pd.DataFrame(results)
            results_df = results_df.sort_values('total_return', ascending=False)
            
            print(f"{'排名':<4} {'股票代码':<12} {'股票名称':<20} {'收益率':<10} {'最终资金':<12} {'买入信号时间':<30}")
            print("-" * 120)
            
            for i, (_, row) in enumerate(results_df.iterrows()):
                buy_signals_display = row.get('buy_signals_time', '无买入信号')
                if len(buy_signals_display) > 28:  # 截断过长的时间字符串
                    buy_signals_display = buy_signals_display[:25] + "..."
                
                print(f"{i+1:<4} {row['symbol']:<12} {row['name'][:18]:<20} "
                      f"{row['total_return']:>8.2%} ${row['final_value']:>10,.0f} {buy_signals_display:<30}")

            # 统计分析
            avg_return = results_df['total_return'].mean()
            median_return = results_df['total_return'].median()
            std_return = results_df['total_return'].std()
            positive_returns = (results_df['total_return'] > 0).sum()
            
            print(f"\n📊 统计分析:")
            print(f"   平均收益率: {avg_return:.2%}")
            print(f"   中位数收益率: {median_return:.2%}")
            print(f"   收益率标准差: {std_return:.2%}")
            print(f"   盈利股票数: {positive_returns}/{len(results)} ({positive_returns/len(results):.1%})")
            
            if len(results) > 0:
                best_stock = results_df.iloc[0]
                worst_stock = results_df.iloc[-1]
                print(f"🏆 最佳表现: {best_stock['symbol']} ({best_stock['total_return']:.2%})")
                print(f"📉 最差表现: {worst_stock['symbol']} ({worst_stock['total_return']:.2%})")
            

            # 🎯 保存回测结果到文件（包含买入信号时间）
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            results_filename = f"backtest_results_{timestamp}.csv"
            results_df.to_csv(results_filename, index=False, encoding='utf-8-sig')
            print(f"\n📄 回测结果已保存至: {results_filename}")
        
    elif choice == '3':
        # 查看今日买入信号
        today = datetime.now().strftime('%Y-%m-%d')
        csv_filename = f"buy_signals_{today}.csv"
        
        if os.path.exists(csv_filename):
            try:
                df = pd.read_csv(csv_filename, encoding='utf-8-sig')
                print(f"\n📄 今日买入信号 ({csv_filename}):")
                print("="*100)
                
                # 🎯 改进的显示格式
                for i, (_, row) in enumerate(df.iterrows()):
                    print(f"\n🔸 信号 #{i+1}")
                    print(f"   股票: {row['股票代码']} - {row['股票名称']}")
                    print(f"   价格: ${row['买入价格']:.2f} (数据日期: {row.get('数据日期', 'N/A')})")
                    print(f"   信号强度: {row['信号强度']:.3f}")
                    print(f"   风控设置: 止盈{row['止盈目标']} / 止损{row['止损线']} / 最大持仓{row['最大持仓天数']}天")
                    print(f"   生成时间: {row['时间']}")
                
                print(f"\n📊 共发现 {len(df)} 个买入信号")
                
                # 🎯 信号质量分析
                if len(df) > 0:
                    avg_signal_strength = df['信号强度'].mean()
                    max_signal_strength = df['信号强度'].max()
                    print(f"📈 平均信号强度: {avg_signal_strength:.3f}")
                    print(f"🎯 最强信号强度: {max_signal_strength:.3f}")
                    
                    strong_signals = df[df['信号强度'] >= 0.8]
                    if len(strong_signals) > 0:
                        print(f"⭐ 强信号({len(strong_signals)}个): 信号强度 ≥ 0.8")
                        for _, row in strong_signals.iterrows():
                            print(f"   🔥 {row['股票代码']} - 强度: {row['信号强度']:.3f}")
                
            except Exception as e:
                print(f"❌ 读取文件失败: {e}")
        else:
            print(f"\n⚪ 今日暂无买入信号文件 ({csv_filename})")
            print("💡 请先运行 '实盘信号扫描' 功能")
            
            # 🎯 检查历史信号文件
            print(f"\n🔍 检查历史信号文件...")
            signal_files = [f for f in os.listdir('.') if f.startswith('buy_signals_') and f.endswith('.csv')]
            if signal_files:
                signal_files.sort(reverse=True)
                print(f"📁 发现 {len(signal_files)} 个历史信号文件:")
                for i, file in enumerate(signal_files[:5]):  # 显示最近5个文件
                    try:
                        df_hist = pd.read_csv(file, encoding='utf-8-sig')
                        print(f"   {i+1}. {file} ({len(df_hist)}个信号)")
                    except:
                        print(f"   {i+1}. {file} (读取失败)")
            else:
                print("📁 未发现历史信号文件")
    
    elif choice == '4':
        # 🎯 策略逻辑验证
        validate_strategy_logic()
        
        # 🎯 额外的实时市场检查
        print(f"\n🌐 市场环境检查:")
        current_time = datetime.now()
        
        # 检查是否在美股交易时间
        # 美东时间 9:30-16:00 (考虑夏令时/冬令时)
        print(f"   当前时间: {current_time.strftime('%Y-%m-%d %H:%M:%S')} (本地时间)")
        
        # 简单的交易时间提示
        weekday = current_time.weekday()
        if weekday < 5:  # 周一到周五
            print("   📅 今日为交易日")
        else:
            print("   📅 今日为非交易日(周末)")
        
        # 数据新鲜度建议
        print(f"\n💡 使用建议:")
        print("   1. 实盘扫描建议在美股收盘后1-2小时执行")
        print("   2. 买入信号建议在下一个交易日开盘时执行")
        print("   3. 严格执行止盈止损，控制风险")
        print("   4. 定期回测验证策略有效性")
    
    elif choice == '5':
        print("\n👋 感谢使用美股暴涨预测量化策略系统！")
        print("💡 投资有风险，入市需谨慎")
        print("📊 建议结合基本面分析，理性投资")
        # break
    
    else:
        print("\n❌ 无效选择，请重新输入 (1-5)")

if __name__ == '__main__':
    with open("input_config.txt", "r") as f:
        input_config = f.read().strip()

    print("🚀 美股暴涨预测量化策略系统启动...")
    print("📅 当前时间:", datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    
    # 🎯 系统初始化检查
    print(f"\n🔍 系统环境检查:")
    
    # 检查必要的库
    required_libs = ['backtrader', 'akshare', 'pandas', 'numpy']
    missing_libs = []
    
    for lib in required_libs:
        try:
            __import__(lib)
            print(f"   ✅ {lib}")
        except ImportError:
            missing_libs.append(lib)
            print(f"   ❌ {lib} (未安装)")
    
    if missing_libs:
        print(f"\n⚠️ 缺少必要库: {', '.join(missing_libs)}")
        print("请使用以下命令安装:")
        print(f"pip install {' '.join(missing_libs)}")
        exit(1)
    
    # 检查配置文件
    if os.path.exists("stock_config.xlsx"):
        print("   ✅ stock_config.xlsx (股票配置文件)")
    else:
        print("   ⚠️ stock_config.xlsx (将使用默认股票列表)")
    
    # 显示策略说明
    print("\n📋 策略核心逻辑:")
    print("🔸 成交量暴涨: 当日成交量超过20日均量2倍 (权重40%)")
    print("🔸 RSI动量: RSI从超卖区快速回升或突破50 (权重30%)")
    print("🔸 MFI资金流: MFI从超卖区(<20)突破阈值 (权重15%)")  # 🎯 新增
    print("🔸 波动率扩张: 当日振幅超过10日平均振幅1.5倍 (权重20%)")
    print("🔸 价格突破: 突破20日均线且单日涨幅>3% (权重10%)")
    print("🔸 综合信号阈值: 0.6 (可在代码中调整)")
    print("🔸 风控设置: 15%止盈 / 8%止损 / 最大持仓10天")
    
    print(f"\n⚠️ 风险提示:")
    print("• 本策略仅供学习研究，不构成投资建议")
    print("• 实盘交易请严格控制仓位，做好风险管理")
    print("• 市场有风险，投资需谨慎")
    
    # 启动主菜单
    main_menu(input_config)  #注：股票日期在getstock文件中设置

