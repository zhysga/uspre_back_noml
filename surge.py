import backtrader as bt
import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
import os
warnings.filterwarnings('ignore')


class MoneyFlowIndex(bt.Indicator):
    """自定义MFI指标"""
    lines = ('mfi',)
    params = (('period', 14),)
    
    def __init__(self):
        # 计算典型价格
        typical_price = (self.data.high + self.data.low + self.data.close) / 3
        # 计算原始资金流
        raw_money_flow = typical_price * self.data.volume
        
        # 计算价格变化方向
        price_up = typical_price > typical_price(-1)
        price_down = typical_price < typical_price(-1)
        
        # 计算正负资金流
        pos_flow = bt.indicators.SumN(raw_money_flow * price_up, period=self.p.period)
        neg_flow = bt.indicators.SumN(raw_money_flow * price_down, period=self.p.period)
        
        # 计算资金比率
        money_ratio = bt.indicators.DivByZero(
            pos_flow, 
            neg_flow, 
            zero=100.0
        )
        
        # 计算MFI
        self.lines.mfi = 100.0 - (100.0 / (1.0 + money_ratio))




class SurgePredictor(bt.Indicator):
    """
    美股暴涨预测复合指标
    结合多个无滞后性的领先指标
    """
    lines = ('surge_signal', 'volume_surge', 'momentum_score', 'volatility_signal', 'mfi_signal')
    
    params = (
            ('period', 20),
            ('volume_threshold', 2.5),
            ('price_threshold', 0.05),
            ('rsi_period', 14),
            ('volatility_period', 10),
            ('mfi_period', 14),        # 新增MFI周期参数
            ('mfi_threshold', 20),     # 新增MFI阈值参数
        )
    
    def __init__(self):
        # 价格相关指标
        self.price_change = self.data.close / self.data.close(-1) - 1
        self.price_ma = bt.indicators.SMA(self.data.close, period=self.params.period)
        
        # 成交量指标
        self.volume_ma = bt.indicators.SMA(self.data.volume, period=self.params.period)
        
        # RSI动量指标
        self.rsi = bt.indicators.RSI(self.data.close, period=self.params.rsi_period)
        
        # 价格区间指标
        self.high_low_range = self.data.high - self.data.low
        self.range_ma = bt.indicators.SMA(self.high_low_range, period=self.params.volatility_period)
        
        # 价格突破信号
        self.price_above_ma = self.data.close > self.price_ma

        # 🎯 新增：MFI指标
        self.mfi = MoneyFlowIndex(self.data, period=self.params.mfi_period)
        
    def next(self):
        # 检查数据长度
        if len(self.data) < max(self.params.period, self.params.rsi_period, self.params.mfi_period):
            # 所有信号置零，包括新的MFI信号
            self.lines.surge_signal[0] = 0
            self.lines.volume_surge[0] = 0
            self.lines.momentum_score[0] = 0
            self.lines.volatility_signal[0] = 0
            self.lines.mfi_signal[0] = 0
            return
            
        # 成交量暴涨信号
        volume_surge = 0
        if self.volume_ma[0] > 0:
            volume_ratio = self.data.volume[0] / self.volume_ma[0]
            volume_surge = 1 if volume_ratio > self.params.volume_threshold else 0
        self.lines.volume_surge[0] = volume_surge
        
        # 动量得分
        momentum_score = 0
        if len(self.rsi) > 5:
            rsi_current = self.rsi[0]
            rsi_prev = self.rsi[-5]
            if rsi_current > rsi_prev and rsi_prev < 40 and rsi_current > 50:
                momentum_score = 1
            elif rsi_current > 50 and self.rsi[-1] <= 50:
                momentum_score = 0.8
        self.lines.momentum_score[0] = momentum_score
        
        # 波动率扩张信号
        volatility_signal = 0
        if len(self.range_ma) > 5 and self.range_ma[0] > 0:
            current_range = self.high_low_range[0]
            avg_range = self.range_ma[0]
            if current_range > avg_range * 1.5:
                volatility_signal = 1
        self.lines.volatility_signal[0] = volatility_signal
        
        # 价格突破确认
        price_breakout = 0
        if (self.price_above_ma[0] and 
            self.price_change[0] > self.params.price_threshold):
            price_breakout = 1

        # 🎯新增：MFI超卖反弹信号
        mfi_signal = 0
        if len(self.mfi) > 1:
            # MFI从超卖区(<20)快速上升突破阈值
            if (self.mfi[0] > self.params.mfi_threshold and 
                self.mfi[-1] < self.params.mfi_threshold):
                mfi_signal = 1
        self.lines.mfi_signal[0] = mfi_signal
        
        
        # 综合信号计算
        # 更新：五维度综合信号计算
        surge_signal = (volume_surge * 0.35 +      # 调整权重
                    momentum_score * 0.25 +     # 调整权重  
                    volatility_signal * 0.15 +  # 调整权重
                    price_breakout * 0.1 +      # 保持权重
                    mfi_signal * 0.15)          # 新增MFI权重
        
        self.lines.surge_signal[0] = surge_signal

class SurgeStrategy(bt.Strategy):
    """
    基于暴涨预测指标的交易策略
    """
    params = (
        ('surge_threshold', 0.8),
        ('stop_loss', 0.08),
        ('take_profit', 0.15),
        ('position_size', 0.95),
        ('hold_period', 10),
        ('is_live_trading', False),
        ('symbol_name', ''),
        ('symbol_code', ''),
        ('latest_price', 0.0),  # 🎯 新增：最新价格参数
        ('data_date', ''),      # 🎯 新增：数据日期参数
    )
    
    def __init__(self):
        self.surge_predictor = SurgePredictor(self.data)
        self.order = None
        self.entry_price = 0
        self.entry_bar = 0
        self.trade_count = 0
        self.signal_recorded = False  # 🎯 新增：信号记录标志
        self.buy_signals = []  # 🎯 新增：记录买入信号时间
    def next(self):
        if self.order:
            return
            
        # 开仓条件
        # 🎯 增强开仓条件：加入MFI确认
        if not self.position and self.surge_predictor.surge_signal[0] > self.params.surge_threshold:
            if (self.surge_predictor.volume_surge[0] > 0 and 
                self.surge_predictor.momentum_score[0] > 0.3 and
                self.surge_predictor.mfi_signal[0] > 0):  # 新增MFI信号确认
                
                size = int(self.broker.getcash() * self.params.position_size / self.data.close[0])
                if size > 0:
                    self.order = self.buy(size=size)
                    self.entry_price = self.data.close[0]
                    self.entry_bar = len(self.data)
                    self.trade_count += 1
                    
                    # # 🎯 新增：记录买入信号时间
                    # buy_time = self.data.datetime.date(0).strftime('%Y-%m-%d')
                    # self.buy_signals.append({
                    #     'date': buy_time,
                    #     'price': self.data.close[0],
                    #     'signal_strength': self.surge_predictor.surge_signal[0]
                    # })

                                    # 🎯 统一：买入信号记录逻辑
                    buy_time = self.data.datetime.date(0).strftime('%Y-%m-%d')
                    signal_data = {
                        'date': buy_time,
                        'price': self.data.close[0],
                        'signal_strength': self.surge_predictor.surge_signal[0]
                    }
                    
                    # 1. 内存列表记录（回测和实盘都记录）
                    self.buy_signals.append(signal_data)

                    # 2. 控制台输出（回测和实盘都输出）
                    print(f"买入信号: {buy_time}, 价格: {self.data.close[0]:.2f}, "
                        f"信号强度: {self.surge_predictor.surge_signal[0]:.3f}")
                        
                    # 🎯 修复：实盘模式下只记录最新信号
                    if self.params.is_live_trading and not self.signal_recorded:
                        # 检查是否是最新的数据点
                        if len(self.data) == len(self.data.close):  # 最后一个数据点
                            self.record_buy_signal()
                            self.signal_recorded = True
                    
                    # print(f"买入信号: {buy_time}, 价格: {self.data.close[0]:.2f}, "
                    #       f"信号强度: {self.surge_predictor.surge_signal[0]:.3f}")        
        # 平仓条件
        elif self.position:
            current_return = (self.data.close[0] - self.entry_price) / self.entry_price
            bars_held = len(self.data) - self.entry_bar
            
            if current_return >= self.params.take_profit:
                self.order = self.sell(size=self.position.size)
                print(f"止盈平仓: 收益率 {current_return:.3f}")
            elif current_return <= -self.params.stop_loss:
                self.order = self.sell(size=self.position.size)
                print(f"止损平仓: 收益率 {current_return:.3f}")
            elif bars_held >= self.params.hold_period:
                self.order = self.sell(size=self.position.size)
                print(f"时间止损: 持仓{bars_held}天, 收益率 {current_return:.3f}")
    
    def record_buy_signal(self):
        """
        🎯 修复：记录买入信号，使用正确的最新价格
        """
        try:
            today = datetime.now().strftime('%Y-%m-%d')
            current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            stock_code = self.params.symbol_code if self.params.symbol_code else 'Unknown'
            
            # 🎯 修复：使用传入的最新价格，而不是策略中的历史价格
            latest_price = self.params.latest_price if self.params.latest_price > 0 else self.data.close[0]
            data_date = self.params.data_date if self.params.data_date else today
            
            buy_record = {
                '日期': today,
                '时间': current_time,
                '股票代码': stock_code,
                '股票名称': self.params.symbol_name,
                '数据日期': data_date,  # 🎯 新增：数据对应的日期
                '买入价格': round(latest_price, 2),  # 🎯 使用最新价格
                '信号强度': round(self.surge_predictor.surge_signal[0], 3),
                '成交量信号': self.surge_predictor.volume_surge[0],
                '动量得分': round(self.surge_predictor.momentum_score[0], 3),
                '波动率信号': self.surge_predictor.volatility_signal[0],
                '建议仓位': f"{self.params.position_size*100:.0f}%",
                'MFI信号': self.surge_predictor.mfi_signal[0],  # 🎯 新增
                '止盈目标': f"{self.params.take_profit*100:.0f}%",
                '止损线': f"{self.params.stop_loss*100:.0f}%",
                '最大持仓天数': self.params.hold_period,
                '状态': '待执行'
            }
            
            csv_filename = f"buy_signals_{today}.csv"
            
            if os.path.exists(csv_filename):
                df_existing = pd.read_csv(csv_filename, encoding='utf-8-sig')
                df_new = pd.DataFrame([buy_record])
                df_combined = pd.concat([df_existing, df_new], ignore_index=True)
                df_combined.to_csv(csv_filename, index=False, encoding='utf-8-sig')
            else:
                df_new = pd.DataFrame([buy_record])
                df_new.to_csv(csv_filename, index=False, encoding='utf-8-sig')
            
            print(f"✅ 买入信号已记录到文件: {csv_filename}")
            print(f"📊 记录详情: {stock_code} ({self.params.symbol_name}) - ${latest_price:.2f} (数据日期: {data_date})")
            
        except Exception as e:
            print(f"❌ 记录买入信号失败: {e}")
            import traceback
            traceback.print_exc()
    
    def notify_order(self, order):
        if order.status in [order.Completed]:
            if order.isbuy():
                print(f"买入执行: 价格 {order.executed.price:.2f}")
            else:
                print(f"卖出执行: 价格 {order.executed.price:.2f}")
        self.order = None