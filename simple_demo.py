from sample_generator import SampleGenerator
import argparse

def generate_ieee9_samples():
    # 初始化采样器
    # 参数: worker_no, total_worker, basic_seed
    sampler = SampleGenerator(worker_no=0, total_worker=1, basic_seed=42)
    
    # 使用基础采样方法生成暂态稳定数据
    sampler.ts_sampler_basic(
        result_path="./data/ieee9_ts_data",  # 结果保存路径
        total_num=100,                  # 总样本数
        round_num=5,                    # 每轮采样数
        cut_length=101,                 # 时间步长截断
        test_per=0.2                    # 测试集比例
    )

if __name__ == '__main__':
    generate_ieee9_samples()