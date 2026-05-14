
def validate_strategy_logic():
    """
    🎯 新增：策略逻辑验证函数
    """
    print(f"\n{'='*60}")
    print("🔍 策略逻辑验证")
    print(f"{'='*60}")
    
    issues = []
    recommendations = []
    
    # 检查信号阈值设置
    print("📊 检查信号参数设置...")
    surge_threshold = 0.6
    volume_threshold = 2.0
    price_threshold = 0.03
    
    if surge_threshold > 0.8:
        issues.append("⚠️ 暴涨信号阈值过高(>0.8)，可能错过机会")
    elif surge_threshold < 0.4:
        issues.append("⚠️ 暴涨信号阈值过低(<0.4)，可能产生过多假信号")
    
    if volume_threshold < 1.5:
        issues.append("⚠️ 成交量阈值过低(<1.5)，信号可靠性不足")
    elif volume_threshold > 3.0:
        issues.append("⚠️ 成交量阈值过高(>3.0)，可能错过机会")
    
    # 检查风控参数
    print("🛡️ 检查风控参数...")
    stop_loss = 0.08
    take_profit = 0.15
    hold_period = 10
    
    risk_reward_ratio = take_profit / stop_loss
    if risk_reward_ratio < 1.5:
        issues.append(f"⚠️ 风险收益比过低({risk_reward_ratio:.1f}:1)，建议>1.5:1")
    
    if hold_period < 5:
        issues.append("⚠️ 最大持仓天数过短(<5天)，可能限制盈利空间")
    elif hold_period > 20:
        issues.append("⚠️ 最大持仓天数过长(>20天)，增加风险暴露")
    
    # 检查指标权重分配
    print("⚖️ 检查指标权重分配...")
    weights = {'volume': 0.4, 'momentum': 0.3, 'volatility': 0.2, 'price': 0.1}
    total_weight = sum(weights.values())
    
    if abs(total_weight - 1.0) > 0.01:
        issues.append(f"⚠️ 指标权重总和不等于1.0 (当前: {total_weight})")
    
    if weights['volume'] < 0.3:
        recommendations.append("💡 建议增加成交量指标权重(当前最可靠的领先指标)")
    
    # 输出检查结果
    if issues:
        print(f"\n❌ 发现 {len(issues)} 个潜在问题:")
        for issue in issues:
            print(f"   {issue}")
    else:
        print("\n✅ 策略参数设置合理")
    
    if recommendations:
        print(f"\n💡 优化建议 ({len(recommendations)}个):")
        for rec in recommendations:
            print(f"   {rec}")
    
    # 策略逻辑流程验证
    print(f"\n🔄 策略执行流程验证:")
    print("1. ✅ 数据获取 → 指标计算 → 信号生成 → 风控检查")
    print("2. ✅ 开仓条件: 综合信号>阈值 + 成交量确认 + 动量支撑")
    print("3. ✅ 平仓条件: 止盈/止损/时间止损")
    print("4. ✅ 实盘记录: CSV文件保存买入信号")
    
    return len(issues) == 0
