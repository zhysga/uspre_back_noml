import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
import os
warnings.filterwarnings('ignore')

def get_us_stock_data_akshare(symbol, period="daily", is_live=False):
    """
    🎯 修复：获取美股数据，确保实盘模式获取最新数据
    """
    try:
        print(f"正在获取 {symbol} 的数据...")
        
        if is_live:
            # 🎯 实盘模式：获取更长时间范围的数据以确保包含最新交易日
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=400)).strftime('%Y%m%d')  # 增加到400天
        else:
            start_date = "20230901"
            end_date = "20250531"
        
        df = ak.stock_us_hist(symbol=symbol, period=period, 
                             start_date=start_date, end_date=end_date, adjust="qfq")
        
        cn_to_en = {
            '日期': 'date',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume',
            '成交额': 'amount',
            '振幅': 'amplitude',
            '涨跌幅': 'change_pct',
            '涨跌额': 'change',
            '换手率': 'turnover_rate'
        }
        
        df.rename(columns=cn_to_en, inplace=True)
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        
        # 🎯 确保数据按日期排序
        df = df.sort_index()
        
        print(f"成功获取 {symbol} 数据，共 {len(df)} 条记录")
        if is_live:
            print(f"📅 实盘数据范围: {df.index[0].strftime('%Y-%m-%d')} 至 {df.index[-1].strftime('%Y-%m-%d')}")
            print(f"📊 最新价格: ${df['close'].iloc[-1]:.2f} ({df.index[-1].strftime('%Y-%m-%d')})")
        
        return df
        
    except Exception as e:
        print(f"获取 {symbol} 数据失败: {e}")
        return None

def get_stock_list_with_names():
    """
    获取美股股票列表
    """
    try:
        df = pd.read_excel("stock_config.xlsx")
        stock_info = dict(zip(df.iloc[:,0].values, df.iloc[:,1].values))
        print(f"📄 从Excel文件读取到 {len(stock_info)} 只股票")
        return stock_info
    except Exception as e:
        print(f"⚠️ 无法读取Excel文件: {e}")
        print("📋 使用默认股票列表")
        stock_info = {
            '105.AAPL': 'Apple Inc.',
            '105.MSFT': 'Microsoft Corporation',
            '105.GOOG': 'Alphabet Inc.',
            '105.AMZN': 'Amazon.com Inc.',
            '105.TSLA': 'Tesla Inc.',
            '105.NVDA': 'NVIDIA Corporation',
            '105.META': 'Meta Platforms Inc.',
            '105.NFLX': 'Netflix Inc.'
        }
    return stock_info
