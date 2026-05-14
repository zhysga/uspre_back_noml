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


def run_backtest(symbol, name=""):
    """
    执行回测
    """
    print(f"\n{'='*60}")
    print(f"开始回测 {symbol} ({name})")
    print(f"{'='*60}")
    
    # 获取历史数据
    data = get_us_stock_data_akshare(symbol, is_live=False)
    if data is None:
        return None
    
    # 添加数据质量检查
    print(f"数据行数: {len(data)}")
    print(f"数据日期范围: {data.index[0]} 到 {data.index[-1]}")
    print(f"数据列: {data.columns.tolist()}")
    print(f"前5行数据:\n{data.head()}")

    
    # validate_result = validate_strategy_logic()  # 注意：当前函数不需要参数
    # if not validate_result:
    #     print("⚠️ 策略逻辑验证失败，可能无法产生交易信号")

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
    
    # 添加策略（回测模式不需要最新价格参数）
    cerebro.addstrategy(SurgeStrategy, 
                      is_live_trading=False,
                      symbol_name=name,
                      symbol_code=symbol)
    
    # 设置初始资金
    # 初始化资金
    initial_cash = 3000
    # 设置初始资金
    cerebro.broker.setcash(initial_cash)
    # 设置交易佣金
    cerebro.broker.setcommission(commission=0.001)
    
    # 添加分析器
    # 添加一个分析器，用于计算策略的收益率
    cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
    # 添加一个分析器，用于计算策略的夏普比率
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    # 添加一个分析器，用于计算策略的最大回撤
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
    # 添加一个分析器，用于分析策略的交易情况
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
    
    print(f'初始资金: ${cerebro.broker.getvalue():,.2f}')
    


    # 运行策略
    try:
        results = cerebro.run()
        strat = results[0]
        
        # 检查策略是否执行了交易
        print(f"策略执行的交易数量: {len(strat.trades) if hasattr(strat, 'trades') else 0}")

        # 输出结果
        final_value = cerebro.broker.getvalue()
        total_return = (final_value - initial_cash) / initial_cash
        
        print(f'最终资金: ${final_value:,.2f}')
        print(f'总收益率: {total_return:.2%}')
        

        # 🎯 新增：格式化买入信号时间
        buy_signals_str = ""
        if hasattr(strat, 'buy_signals') and strat.buy_signals:
            buy_dates = [signal['date'] for signal in strat.buy_signals]
            buy_signals_str = "; ".join(buy_dates)
            print(f'买入信号执行时间: {buy_signals_str}')
            print(f'买入信号详情: {strat.buy_signals}')
        else:
            buy_signals_str = "无买入信号"
            print('买入信号执行时间: 无买入信号')

        # 详细分析结果
        try:
            returns_analysis = strat.analyzers.returns.get_analysis()
            if 'rnorm100' in returns_analysis:
                print(f'年化收益率: {returns_analysis["rnorm100"]:.2%}')
        except:
            pass
        
        try:
            sharpe_analysis = strat.analyzers.sharpe.get_analysis()
            if 'sharperatio' in sharpe_analysis and sharpe_analysis['sharperatio'] is not None:
                print(f'夏普比率: {sharpe_analysis["sharperatio"]:.2f}')
        except:
            pass
        
        try:
            dd_analysis = strat.analyzers.drawdown.get_analysis()
            if 'max' in dd_analysis and 'drawdown' in dd_analysis['max']:
                print(f'最大回撤: {dd_analysis["max"]["drawdown"]:.2%}')
        except:
            pass
        
        try:
            trades_analysis = strat.analyzers.trades.get_analysis()
            if 'total' in trades_analysis and 'total' in trades_analysis['total']:
                total_trades = trades_analysis['total']['total']
                won_trades = trades_analysis.get('won', {}).get('total', 0)
                if total_trades > 0:
                    win_rate = won_trades / total_trades
                    print(f'总交易次数: {total_trades}')
                    print(f'胜率: {win_rate:.2%}')
        except:
            pass
        
        return {
            'symbol': symbol,
            'name': name,
            'final_value': final_value,
            'total_return': total_return,
            'data_points': len(data),
            'buy_signals_time': buy_signals_str  # 🎯 新增：买入信号时间
        }
        
    except Exception as e:
        print(f"回测执行失败: {e}")
        return None