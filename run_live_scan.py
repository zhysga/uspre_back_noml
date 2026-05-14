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
from validate_strategy_logic import *


def run_live_scan():
    """
    🎯 修复：实盘扫描模式，确保使用最新价格
    """
    print(f"\n{'='*60}")
    print(f"🔴 实盘信号扫描模式 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")
    
    stock_info = get_stock_list_with_names()
    buy_signals = []
    
    for symbol, name in stock_info.items():
        try:
            print(f"\n📊 扫描 {symbol} ({name})...")
            
            # 🎯 获取实时数据
            data = get_us_stock_data_akshare(symbol, is_live=True)
            if data is None or len(data) < 50:
                print(f"❌ {symbol} 数据不足，跳过")
                continue
            
            # 🎯 获取最新价格和日期
            latest_price = data['close'].iloc[-1]
            latest_date = data.index[-1].strftime('%Y-%m-%d')
            
            # 🎯 检查数据是否足够新（最近5个交易日内）
            days_old = (datetime.now() - data.index[-1]).days
            if days_old > 5:
                print(f"⚠️ {symbol} 数据过旧 ({days_old}天前)，但仍进行分析...")
            
            # 创建Cerebro引擎
            cerebro = bt.Cerebro()
            
            # 添加数据
            feed = bt.feeds.PandasData(
                dataname=data,
                datetime=None,
                open='open',
                high='high',
                low='low',
                close='close',
                volume='volume',
                openinterest=-1
            )
            cerebro.adddata(feed)
            
            # 🎯 修复：传入最新价格和数据日期
            cerebro.addstrategy(SurgeStrategy, 
                              is_live_trading=True,
                              symbol_name=name,
                              symbol_code=symbol,
                              latest_price=latest_price,  # 🎯 传入最新价格
                              data_date=latest_date)       # 🎯 传入数据日期
            
            # 设置初始资金
            cerebro.broker.setcash(10000)
            cerebro.broker.setcommission(commission=0.001)
            
            # 运行策略
            results = cerebro.run()
            
            # 检查是否有买入信号
            strat = results[0]
            if strat.trade_count > 0:
                buy_signals.append({
                    'symbol': symbol,
                    'name': name,
                    'price': latest_price,  # 🎯 使用最新价格
                    'date': latest_date,    # 🎯 添加数据日期
                    'signal_count': strat.trade_count,
                    'days_old': days_old
                })
                print(f"✅ {symbol} 发现买入信号！最新价格: ${latest_price:.2f} ({latest_date})")
            else:
                print(f"⚪ {symbol} 暂无买入信号")
                
        except Exception as e:
            print(f"❌ 扫描 {symbol} 失败: {e}")
            import traceback
            traceback.print_exc()  # 🎯 添加详细错误信息
            continue
    
    # 汇总结果
    if buy_signals:
        print(f"\n{'='*60}")
        print(f"🎯 今日买入信号汇总 ({len(buy_signals)}个)")
        print(f"{'='*60}")
        
        for signal in buy_signals:
            data_freshness = "🟢 最新" if signal['days_old'] <= 1 else f"🟡 {signal['days_old']}天前"
            print(f"📈 {signal['symbol']} ({signal['name']}) - "
                  f"价格: ${signal['price']:.2f} ({signal['date']}) {data_freshness}")
        
        # 显示CSV文件位置
        today = datetime.now().strftime('%Y-%m-%d')
        csv_filename = f"buy_signals_{today}.csv"
        if os.path.exists(csv_filename):
            print(f"\n📄 详细信号记录已保存至: {csv_filename}")
            
            # 🎯 显示CSV内容预览
            try:
                df = pd.read_csv(csv_filename, encoding='utf-8-sig')
                print(f"\n📋 信号详情预览:")
                print("-" * 80)
                for _, row in df.iterrows():
                    print(f"🔸 {row['股票代码']} - {row['股票名称']}")
                    print(f"   💰 买入价格: ${row['买入价格']:.2f} (数据日期: {row['数据日期']})")
                    print(f"   📊 信号强度: {row['信号强度']:.3f}")
                    print(f"   🎯 止盈目标: {row['止盈目标']}, 止损线: {row['止损线']}")
                    print()
            except Exception as e:
                print(f"⚠️ 无法预览CSV内容: {e}")
    else:
        print(f"\n⚪ 今日暂无买入信号")
        print("💡 可能原因:")
        print("   - 市场条件不满足策略要求")
        print("   - 数据获取延迟")
        print("   - 策略参数过于严格")
    
    return buy_signals
