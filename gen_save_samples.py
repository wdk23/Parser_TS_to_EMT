from sample_generator import SampleGenerator
import pathlib

def generate_ieee39_data():
    sampler = SampleGenerator(worker_no=0, total_worker=1, basic_seed=42)

    sampler.debugger_func()
    total_scenarios = sampler.ts_sampler_with_config_storage(
        result_path=pathlib.Path("./data/ts_data_ieee39"),#可更改
        pf_scenarios_count=3,    
        fault_scenarios_count=3, 
        start_time=2.0,
        entire_duration=10.0,
        cut_length=1001,
        test_per=0
    )
    
    print(f"TS数据生成完成，共生成 {total_scenarios} 个有效场景")
    return total_scenarios

if __name__ == '__main__':
    print("=" * 60)
    print("开始生成TS机电暂态模拟数据")
    print("=" * 60)
    generate_ieee39_data()