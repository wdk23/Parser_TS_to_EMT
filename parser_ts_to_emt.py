import numpy as np
import pathlib
import os
import cloudpss
from typing import List,Dict
import time
import matplotlib.pyplot as plt
from construct_cloudpss import construct_cloudpss_model
from py_psops import Py_PSOPS

def set_pf(pf_config,model:cloudpss.Model):
    """
    先获取PV节点（generator）的元件
    关键：cloudpss GenXX中XX与gen_bus_name相同
    gen_bus_name->HASH(bus_name,gen_name,)
    再确定PQ节点（load）的原件
    """
    S_base=100
    gen_bus_names=pf_config['gen_bus_names'].tolist()
    gen_voltages= pf_config['gen_voltages'].tolist()
    gen_powers=pf_config['gen_powers'].tolist()

    slack_info=pf_config['slack_info']
    slack_gen_no=slack_info['gen_no'].item()
    slack_bus_name=slack_info['bus_name'].item()
    slack_bus_no=slack_info['bus_no']

    load_bus_names=pf_config['load_bus_names'].tolist()
    load_p=pf_config['load_p'].tolist()
    load_q=pf_config['load_q'].tolist()#use tolist() because of data type error

    assert len(gen_bus_names)==len(gen_voltages)==len(gen_powers), "generator data insufficient"
    comp_gens = model.getComponentsByRid('model/CloudPSS/SyncGeneratorRouter')
    gens_name_to_key = {}#hash bus_name in psops->key in cloudpss
    for gen_key in comp_gens:
        gen_comp=model.getComponentByKey(gen_key)
        gen_name=gen_comp.args['Name']#GenXX not sorted
        bus_name = "BUS-" + gen_name[3:]
        gens_name_to_key[bus_name]=gen_key
    
    for i in range(len(gen_bus_names)):
        gen_bus_name=gen_bus_names[i]
        comp_gen=model.getComponentByKey(gens_name_to_key[gen_bus_name])
        if i==slack_gen_no:
            comp_gen.args['BusType']='2'#slack
            comp_gen.args['pf_V']=str(gen_voltages[i])
            comp_gen.args['pf_Theta']=str(0)
        else:
            comp_gen.args['BusType']='1'#PV
            comp_gen.args['pf_V']=str(gen_voltages[i])
            comp_gen.args['pf_P']=str(gen_powers[i]*S_base)

    assert len(load_bus_names)==len(load_p)==len(load_q), "load data insufficient"
    comp_loads = model.getComponentsByRid('model/CloudPSS/_newExpLoad_3p')
    loads_name_to_key = {}#hash bus_name in psops->key in cloudpss
    for load_key in comp_loads:
        load_comp=model.getComponentByKey(load_key)
        load_name=load_comp.args['Name']#load-XX not sorted
        bus_name = "BUS-" + load_name[5:]
        loads_name_to_key[bus_name]=load_key
    
    for i in range(len(load_bus_names)):
        load_bus_name=load_bus_names[i]
        comp_load=model.getComponentByKey(loads_name_to_key[load_bus_name])
        comp_load.args['NP']['source']=str(0)
        comp_load.args['NQ']['source']=str(0)
        comp_load.args['p']['source']=str(load_p[i]*S_base)
        comp_load.args['q']['source']=str(load_q[i]*S_base)

    model_key=pathlib.Path(model.rid).name
    model.save(model_key)
    pass

def set_emt_fault(fault_config,model:cloudpss.Model):
    """
    fault_config
    """
    faulted_lines=fault_config['faulted_lines'],
    bus_i_names=fault_config['bus_i_names'],
    bus_j_names=fault_config['bus_j_names'],
    locations=fault_config['locations'][0],
    durations=fault_config['durations'][0],
    start_time=fault_config['start_time']

    comp_fault = model.getComponentsByRid('model/CloudPSS/Fault-Event')['component_fault_event_1']
    comp_lines=model.getComponentsByRid('model/CloudPSS/TransmissionLine')

    lines_name_to_key = {}#hash bus_name in psops->key in cloudpss
    for line_key in comp_lines:
        line_comp=model.getComponentByKey(line_key)
        line_name=line_comp.args['Name']#GenXX not sorted
        _, bus_i, bus_j = line_name.rsplit('-', 2) 
        combined_bus_name=bus_i+'-'+bus_j
        lines_name_to_key[combined_bus_name]=line_key

    comp_fault['args']['componentList']=[]
    for i in range(len(faulted_lines)):
        _,bus_i=bus_i_names[i][0].item().rsplit('-',1)
        _,bus_j=bus_j_names[i][0].item().rsplit('-',1)
        line_bus_name=bus_i+'-'+bus_j
        comp_faulted_line=model.getComponentByKey(lines_name_to_key[line_bus_name])
        line_dictionary={}
        line_dictionary['0']=comp_faulted_line.id
        line_dictionary['1']=comp_faulted_line.label
        line_dictionary['eid']=114514
        comp_fault['props']['enabled']=True
        comp_fault['args']['componentList'].append(line_dictionary)
        comp_fault['args']['percent']=locations[i]#目前逻辑有误，应该分成不同fault元件，不过目前N-1故障，不考虑
        comp_fault['args']['faultStartTime']=start_time
        comp_fault['args']['faultEndTime']=start_time+durations[i]+0.1
        comp_fault['args']['cutLineTime']=start_time+durations[i]
    
    model_key=pathlib.Path(model.rid).name
    model.save(model_key)

    pass

def run_emt_pf(model:cloudpss.Model):
    config = model.configs[0]
    job = model.jobs[0]#获取计算方案，这里[0]表示第一个计算方案，为默认的潮流计算方案
    runner = model.runPowerFlow(job,config)
    while not runner.status():#this step is neccessary because the task will not be completed immediately
        time.sleep(0.1)
    Buses = runner.result.getBuses()
    #runner.result.powerFlowModify(model)
    bus_ids=Buses[0]['data']['columns'][0]['data']
    bus_names=[]
    for bus_id in bus_ids:
        bus_comp=model.getComponentByKey(bus_id)
        bus_name=bus_comp['args']['Name']
        bus_names.append(bus_name)
    s_base=100
    Vm = Buses[0]['data']['columns'][2]['data']
    Va = Buses[0]['data']['columns'][3]['data']
    Pg = [x / s_base for x in Buses[0]['data']['columns'][4]['data']]
    Qg = [x / s_base for x in Buses[0]['data']['columns'][5]['data']]
    Pl = [x / s_base for x in Buses[0]['data']['columns'][6]['data']]
    Ql = [x / s_base for x in Buses[0]['data']['columns'][7]['data']]

    return bus_names,Vm,Va,Pg,Qg,Pl,Ql

def run_ts_pf():#datafile dir already made clear in config.txt
    api=Py_PSOPS()
    api.cal_power_flow_basic_nr()
    bus_all_lf_result=api.get_bus_all_lf_result()# load flow all bus result, V, θ, Pg, Qg, Pl, Ql
    bus_list=np.arange(api.get_bus_number()) 
    bus_names=api.get_bus_all_name(bus_list=bus_list)
    Vm=bus_all_lf_result[:,0]
    Va=bus_all_lf_result[:,1]
    Pg=bus_all_lf_result[:,2]
    Qg=bus_all_lf_result[:,3]
    Pl=bus_all_lf_result[:,4]
    Ql=bus_all_lf_result[:,5]
    return bus_names,Vm,Va,Pg,Qg,Pl,Ql

def run_emt_fault(model: cloudpss.Model) -> Dict[str, Dict[str, np.ndarray]]:
    config = model.configs[0]
    job = model.jobs[1]

    runner = model.runEMT(job, config)

    while not runner.status():
        '''
        logs = runner.result.getLogs()
        for log in logs:
            print(log)
        '''
        time.sleep(0.1)
    print("仿真完成！")

    rotor_angle = runner.result.getPlot(2) 
    rotation_speed = runner.result.getPlot(0) 
    voltage_amp =runner.result.getPlot(3)
    waveforms_data={}
    waveforms_data['rotor_angle']=rotor_angle['data']['traces']
    waveforms_data['rotation_speed']=rotation_speed['data']['traces']
    waveforms_data['voltage_amp']=voltage_amp['data']['traces']
    total_time=job['args']['end_time']-job['args']['begin_time']
    emt_step=total_time/(len(rotor_angle['data']['traces'][0]['y'])-1)#并非积分步长！
    return waveforms_data,emt_step

def compare_waveforms(ts_waveforms, ts_step,emt_waveforms,emt_step,save_path):
    #ts_waveforms[k] shape: (total_step,gen_num)
    #emt_waveforms[k] len: gen_num, emt_waveforms[k]['rotor_angle'][gen_no][y] is waveform
    plot_titles=['rotor_angle','rotation_speed','voltage_amp']
    for k in range(len(emt_waveforms)):
        gen_nums=len(emt_waveforms[k])
        for i in range(gen_nums):
            plot_title=plot_titles[i]
            ts_plot=ts_waveforms[k][plot_title][:,i]
            ts_plot_t=np.arange(0,(len(ts_plot))*ts_step,ts_step)
            emt_plot=emt_waveforms[k][plot_title][i]['y']
            emt_plot_t=emt_waveforms[k][plot_title][i]['x']
            #emt_plot_t=np.arange(0,(len(emt_plot)+1)*emt_step,emt_step)
            plt.figure()
            plt.plot(emt_plot_t,emt_plot, label='EMT Waveform', color='blue', linestyle='-')
            plt.plot(ts_plot_t, ts_plot, label='TS Waveform', color='red', linestyle='-')
            plt.legend()
            plt.xlabel('t')
            plt.ylabel(plot_title)
            plt.title(f'EMT v. TS({plot_title})')
            filename = f"{plot_title}_{k:06d}.png"
            save_path_full=os.path.join(save_path, filename)
            plt.savefig(save_path_full)

def parser_ts_to_emt(configs_path,model):

    configs_dir = pathlib.Path(configs_path)
    config_files = sorted(configs_dir.glob("config_*.npz"))
    
    print(f"找到 {len(config_files)} 个配置文件")
    emt_waveforms=[]
    for config_file in config_files:
        print(f"\n处理配置文件: {config_file.name}")
        
        config_data = np.load(config_file, allow_pickle=True)
        pf_config = config_data['power_flow'].item()
        fault_config = config_data['fault'].item()
        
        set_pf(pf_config,model)
        #run_pf(model)
        set_emt_fault(fault_config,model)
        emt_waveform,emt_step=run_emt_fault(model)
        emt_waveforms.append(emt_waveform)

    return emt_waveforms,emt_step

def load_ts_waveforms(waveforms_path):
    waveforms_file = pathlib.Path(waveforms_path)
    waveforms_data = np.load(waveforms_file, allow_pickle=True)
    ts_step=waveforms_data['step']
    ts_waveforms=[]#大小有问题5*5时，i=5
    for i in range(waveforms_data['size']):
        generator_info=waveforms_data['generator_info'][i]
        bus_voltage=waveforms_data['bus_voltage'][i]
        acline_power=waveforms_data['acline_power'][i]

        rotor_angle = generator_info[:, :, 0]  # 转子功角

        rotation_speed = generator_info[:, :, 1]  # 转速
        normalized_rotation_speed = rotation_speed / rotation_speed[[0], :] #TS归一化（EMT给出的是归一化的结果

        voltage_amp = generator_info[:, :, 2]  # 机端电压幅值

        ts_waveform={}
        ts_waveform['rotor_angle']=rotor_angle
        ts_waveform['rotation_speed']=normalized_rotation_speed
        ts_waveform['voltage_amp']=voltage_amp
        ts_waveforms.append(ts_waveform)
    return ts_waveforms,ts_step

def process_all_scenarios(base_path,model:cloudpss.Model):
    base_dir = pathlib.Path(base_path)
    
    configs_path = base_dir / "configs"
    emt_waveforms,emt_step=parser_ts_to_emt(configs_path,model)
    
    waveforms_path = base_dir / "ts_waveforms.npz"
    ts_waveforms,ts_step = load_ts_waveforms(waveforms_path)

    save_path=base_dir/"plot"
    compare_waveforms(ts_waveforms, ts_step,emt_waveforms,emt_step,save_path) 
    
    return ts_waveforms
'''
def compare_powerflow(ts_data_path, model):  # only be used for PF comparison
    emt_bus_names, emt_Vm, emt_Va, emt_Pg, emt_Qg, emt_Pl, emt_Ql = run_emt_pf(model=model)
    ts_bus_names, ts_Vm, ts_Va, ts_Pg, ts_Qg, ts_Pl, ts_Ql = run_ts_pf()

    aligned_data = align_bus_data_extended(
        emt_bus_names, emt_Vm, emt_Va, emt_Pg, emt_Qg, emt_Pl, emt_Ql,
        ts_bus_names, ts_Vm, ts_Va, ts_Pg, ts_Qg, ts_Pl, ts_Ql
    )
    for i in range(len(aligned_data['bus_names'])):
        print(aligned_data['bus_names'][i],aligned_data['emt_Qg'][i],aligned_data['ts_Qg'][i])
        
    plot_aligned_results(
        aligned_data['emt_Vm'], aligned_data['emt_Va'], 
        aligned_data['ts_Vm'], aligned_data['ts_Va'], 
        aligned_data['bus_names']
    )
    #plot_power_comparison(aligned_data)
    
    return aligned_data

def align_bus_data_extended(emt_bus_names, emt_Vm, emt_Va, emt_Pg, emt_Qg, emt_Pl, emt_Ql,
                           ts_bus_names, ts_Vm, ts_Va, ts_Pg, ts_Qg, ts_Pl, ts_Ql):#AI generated
    """
    对齐EMT和TS的母线数据（包括功率数据）
    
    参数:
    emt_bus_names, emt_Vm, emt_Va, emt_Pg, emt_Qg, emt_Pl, emt_Ql: EMT系统数据
    ts_bus_names, ts_Vm, ts_Va, ts_Pg, ts_Qg, ts_Pl, ts_Ql: TS系统数据
    
    返回:
    字典包含所有对齐后的数据
    """
    # 确保数组类型
    emt_bus_names = np.array(emt_bus_names, dtype=str)
    ts_bus_names = np.array(ts_bus_names, dtype=str)
    
    # 检查母线名称是否一致（只是顺序不同）
    emt_set = set(emt_bus_names)
    ts_set = set(ts_bus_names)
    
    if emt_set != ts_set:
        print(f"警告: 母线集合不完全一致")
        print(f"EMT特有母线: {emt_set - ts_set}")
        print(f"TS特有母线: {ts_set - emt_set}")
        
        # 取交集（共同母线）
        common_buses = sorted(list(emt_set & ts_set))
    else:
        common_buses = sorted(list(emt_set))
    
    # 创建从母线名称到索引的映射
    emt_name_to_idx = {name: i for i, name in enumerate(emt_bus_names)}
    ts_name_to_idx = {name: i for i, name in enumerate(ts_bus_names)}
    
    # 按照母线名称排序
    common_buses_sorted = sorted(common_buses)
    
    # 对齐电压数据
    emt_Vm_aligned = np.array([emt_Vm[emt_name_to_idx[bus]] for bus in common_buses_sorted])
    emt_Va_aligned = np.array([emt_Va[emt_name_to_idx[bus]] for bus in common_buses_sorted])
    ts_Vm_aligned = np.array([ts_Vm[ts_name_to_idx[bus]] for bus in common_buses_sorted])
    ts_Va_aligned = np.array([ts_Va[ts_name_to_idx[bus]] for bus in common_buses_sorted])
    
    # 对齐功率数据
    emt_Pg_aligned = np.array([emt_Pg[emt_name_to_idx[bus]] for bus in common_buses_sorted])
    emt_Qg_aligned = np.array([emt_Qg[emt_name_to_idx[bus]] for bus in common_buses_sorted])
    emt_Pl_aligned = np.array([emt_Pl[emt_name_to_idx[bus]] for bus in common_buses_sorted])
    emt_Ql_aligned = np.array([emt_Ql[emt_name_to_idx[bus]] for bus in common_buses_sorted])
    
    ts_Pg_aligned = np.array([ts_Pg[ts_name_to_idx[bus]] for bus in common_buses_sorted])
    ts_Qg_aligned = np.array([ts_Qg[ts_name_to_idx[bus]] for bus in common_buses_sorted])
    ts_Pl_aligned = np.array([ts_Pl[ts_name_to_idx[bus]] for bus in common_buses_sorted])
    ts_Ql_aligned = np.array([ts_Ql[ts_name_to_idx[bus]] for bus in common_buses_sorted])
    
    # 返回所有对齐后的数据
    return {
        'bus_names': common_buses_sorted,
        'emt_Vm': emt_Vm_aligned,
        'emt_Va': emt_Va_aligned,
        'emt_Pg': emt_Pg_aligned,
        'emt_Qg': emt_Qg_aligned,
        'emt_Pl': emt_Pl_aligned,
        'emt_Ql': emt_Ql_aligned,
        'ts_Vm': ts_Vm_aligned,
        'ts_Va': ts_Va_aligned,
        'ts_Pg': ts_Pg_aligned,
        'ts_Qg': ts_Qg_aligned,
        'ts_Pl': ts_Pl_aligned,
        'ts_Ql': ts_Ql_aligned
    }

def plot_power_comparison(aligned_data):#AI generated
    """
    绘制功率数据对比图
    
    参数:
    aligned_data: 对齐后的数据字典
    """
    bus_names = aligned_data['bus_names']
    x_indices = np.arange(len(bus_names))
    
    # 创建4个子图，分别对应Pg, Qg, Pl, Ql
    fig, axes = plt.subplots(2, 2, figsize=(16, 10))
    
    # Pg对比图
    ax1 = axes[0, 0]
    ax1.plot(x_indices, aligned_data['emt_Pg'], 'bo-', label='EMT', alpha=0.7, linewidth=2, markersize=4)
    ax1.plot(x_indices, aligned_data['ts_Pg'], 'ro-', label='TS', alpha=0.7, linewidth=2, markersize=4)
    ax1.set_xlabel('Bus Index', fontsize=12)
    ax1.set_ylabel('Active Power Generation (MW)', fontsize=12)
    ax1.set_title('Active Power Generation (Pg) Comparison', fontsize=14)
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)
    ax1.tick_params(axis='both', which='major', labelsize=9)
    
    # Qg对比图
    ax2 = axes[0, 1]
    ax2.plot(x_indices, aligned_data['emt_Qg'], 'bo-', label='EMT', alpha=0.7, linewidth=2, markersize=4)
    ax2.plot(x_indices, aligned_data['ts_Qg'], 'ro-', label='TS', alpha=0.7, linewidth=2, markersize=4)
    ax2.set_xlabel('Bus Index', fontsize=12)
    ax2.set_ylabel('Reactive Power Generation (MVar)', fontsize=12)
    ax2.set_title('Reactive Power Generation (Qg) Comparison', fontsize=14)
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3)
    ax2.tick_params(axis='both', which='major', labelsize=9)
    
    # Pl对比图
    ax3 = axes[1, 0]
    ax3.plot(x_indices, aligned_data['emt_Pl'], 'bo-', label='EMT', alpha=0.7, linewidth=2, markersize=4)
    ax3.plot(x_indices, aligned_data['ts_Pl'], 'ro-', label='TS', alpha=0.7, linewidth=2, markersize=4)
    ax3.set_xlabel('Bus Index', fontsize=12)
    ax3.set_ylabel('Active Power Load (MW)', fontsize=12)
    ax3.set_title('Active Power Load (Pl) Comparison', fontsize=14)
    ax3.legend(fontsize=10)
    ax3.grid(True, alpha=0.3)
    ax3.tick_params(axis='both', which='major', labelsize=9)
    
    # Ql对比图
    ax4 = axes[1, 1]
    ax4.plot(x_indices, aligned_data['emt_Ql'], 'bo-', label='EMT', alpha=0.7, linewidth=2, markersize=4)
    ax4.plot(x_indices, aligned_data['ts_Ql'], 'ro-', label='TS', alpha=0.7, linewidth=2, markersize=4)
    ax4.set_xlabel('Bus Index', fontsize=12)
    ax4.set_ylabel('Reactive Power Load (MVar)', fontsize=12)
    ax4.set_title('Reactive Power Load (Ql) Comparison', fontsize=14)
    ax4.legend(fontsize=10)
    ax4.grid(True, alpha=0.3)
    ax4.tick_params(axis='both', which='major', labelsize=9)
    
    # 设置x轴刻度（母线名称）
    for ax in [ax1, ax2, ax3, ax4]:
        if len(bus_names) <= 30:  # 如果母线数量较少，可以全部显示
            ax.set_xticks(x_indices)
            ax.set_xticklabels(bus_names, rotation=45, ha='right', fontsize=8)
        else:  # 如果母线数量多，只显示部分
            step = max(1, len(bus_names) // 15)
            ax.set_xticks(x_indices[::step])
            ax.set_xticklabels(bus_names[::step], rotation=45, ha='right', fontsize=8)
    
    plt.tight_layout()
    plt.show(block=True)
    
    # 计算并显示功率数据的最大差异
    Pg_diff = aligned_data['emt_Pg'] - aligned_data['ts_Pg']
    Qg_diff = aligned_data['emt_Qg'] - aligned_data['ts_Qg']
    Pl_diff = aligned_data['emt_Pl'] - aligned_data['ts_Pl']
    Ql_diff = aligned_data['emt_Ql'] - aligned_data['ts_Ql']
    
    max_Pg_diff_idx = np.argmax(np.abs(Pg_diff))
    max_Qg_diff_idx = np.argmax(np.abs(Qg_diff))
    max_Pl_diff_idx = np.argmax(np.abs(Pl_diff))
    max_Ql_diff_idx = np.argmax(np.abs(Ql_diff))
    
    print(f"有功发电最大差异: {np.max(np.abs(Pg_diff)):.6f} MW (母线 {bus_names[max_Pg_diff_idx]})")
    print(f"无功发电最大差异: {np.max(np.abs(Qg_diff)):.6f} MVar (母线 {bus_names[max_Qg_diff_idx]})")
    print(f"有功负荷最大差异: {np.max(np.abs(Pl_diff)):.6f} MW (母线 {bus_names[max_Pl_diff_idx]})")
    print(f"无功负荷最大差异: {np.max(np.abs(Ql_diff)):.6f} MVar (母线 {bus_names[max_Ql_diff_idx]})")

def align_bus_data(emt_bus_names, emt_Vm, emt_Va, ts_bus_names, ts_Vm, ts_Va):  # AI generated
    """
    对齐EMT和TS的母线数据（假设只是顺序打乱，母线名称完全一致）
    
    参数:
    emt_bus_names: EMT系统的母线名称数组 (str格式)
    emt_Vm: EMT系统的电压幅值数组
    emt_Va: EMT系统的电压相角数组 (度)
    ts_bus_names: TS系统的母线名称数组
    ts_Vm: TS系统的电压幅值数组
    ts_Va: TS系统的电压相角数组 (度)
    
    返回:
    对齐后的数据：emt_Vm_aligned, emt_Va_aligned, ts_Vm_aligned, ts_Va_aligned, bus_names_sorted
    """
    # 确保数组类型
    emt_bus_names = np.array(emt_bus_names, dtype=str)
    ts_bus_names = np.array(ts_bus_names, dtype=str)
    
    # 检查母线名称是否一致（只是顺序不同）
    emt_set = set(emt_bus_names)
    ts_set = set(ts_bus_names)
    
    if emt_set != ts_set:
        print(f"警告: 母线集合不完全一致")
        print(f"EMT特有母线: {emt_set - ts_set}")
        print(f"TS特有母线: {ts_set - emt_set}")
        
        # 取交集（共同母线）
        common_buses = sorted(list(emt_set & ts_set))
    else:
        common_buses = sorted(list(emt_set))
    
    # 创建从母线名称到索引的映射
    emt_name_to_idx = {name: i for i, name in enumerate(emt_bus_names)}
    ts_name_to_idx = {name: i for i, name in enumerate(ts_bus_names)}
    
    # 按照母线名称排序
    common_buses_sorted = sorted(common_buses)
    
    # 对齐数据
    emt_Vm_aligned = np.array([emt_Vm[emt_name_to_idx[bus]] for bus in common_buses_sorted])
    emt_Va_aligned = np.array([emt_Va[emt_name_to_idx[bus]] for bus in common_buses_sorted])
    ts_Vm_aligned = np.array([ts_Vm[ts_name_to_idx[bus]] for bus in common_buses_sorted])
    ts_Va_aligned = np.array([ts_Va[ts_name_to_idx[bus]] for bus in common_buses_sorted])
    
    # 返回排序后的母线名称作为bus_names_sorted
    return emt_Vm_aligned, emt_Va_aligned, ts_Vm_aligned, ts_Va_aligned, common_buses_sorted

def plot_aligned_results(emt_Vm, emt_Va, ts_Vm, ts_Va, bus_indices):  # AI generated
    """
    绘制对齐后的电压幅值和相角对比图
    
    参数:
    emt_Vm, emt_Va: 对齐后的EMT电压幅值和相角
    ts_Vm, ts_Va: 对齐后的TS电压幅值和相角
    bus_indices: 母线编号列表
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))
    
    # 电压幅值对比图
    ax1.plot(bus_indices, emt_Vm, 'bo-', label='EMT', alpha=0.7, linewidth=2, markersize=6)
    ax1.plot(bus_indices, ts_Vm, 'ro-', label='TS', alpha=0.7, linewidth=2, markersize=6)
    ax1.set_xlabel('Bus Index', fontsize=12)
    ax1.set_ylabel('Voltage Magnitude (pu)', fontsize=12)
    ax1.set_title('Voltage Magnitude Comparison: EMT vs TS', fontsize=14)
    ax1.legend(fontsize=12)
    ax1.grid(True, alpha=0.3)
    ax1.tick_params(axis='both', which='major', labelsize=10)
    
    # 电压相角对比图
    ax2.plot(bus_indices, emt_Va, 'bo-', label='EMT', alpha=0.7, linewidth=2, markersize=6)
    ax2.plot(bus_indices, ts_Va, 'ro-', label='TS', alpha=0.7, linewidth=2, markersize=6)
    ax2.set_xlabel('Bus Index', fontsize=12)
    ax2.set_ylabel('Voltage Angle (degrees)', fontsize=12)
    ax2.set_title('Voltage Angle Comparison: EMT vs TS', fontsize=14)
    ax2.legend(fontsize=12)
    ax2.grid(True, alpha=0.3)
    ax2.tick_params(axis='both', which='major', labelsize=10)
    
    plt.tight_layout()
    plt.show(block=True)
    
    # 计算并显示最大差异
    Vm_diff = emt_Vm - ts_Vm
    Va_diff = emt_Va - ts_Va
    
    max_Vm_diff_idx = bus_indices[np.argmax(np.abs(Vm_diff))]
    max_Va_diff_idx = bus_indices[np.argmax(np.abs(Va_diff))]
    
    print(f"电压幅值最大差异: {np.max(np.abs(Vm_diff)):.6f} pu (母线 {max_Vm_diff_idx})")
    print(f"电压相角最大差异: {np.max(np.abs(Va_diff)):.6f} 度 (母线 {max_Va_diff_idx})")
'''
if __name__ == '__main__':
    os.environ['CLOUDPSS_API_URL'] = 'https://cloudpss.net/'
    cloudpss.setToken('eyJhbGciOiJFUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6MTE1MDEsInVzZXJuYW1lIjoid2FuZ2RrMjMiLCJzY29wZXMiOlsibW9kZWw6OTgzNjciLCJmdW5jdGlvbjo5ODM2NyIsImFwcGxpY2F0aW9uOjMyODMxIl0sInJvbGVzIjpbIndhbmdkazIzIl0sInR5cGUiOiJhcHBseSIsImV4cCI6MTc4MDMwMjczNywibm90ZSI6InRzX2VtdF9wYXJzZXIiLCJpYXQiOjE3NjQ3NTA3Mzd9.EyTVg9U2j9PodugSLO1LWkJ1s9fFtJu2uQZ9Xzz1Y2JDQwDueTWwy0YuMGxX2Ndc-DbfSY9yMG7DQ23tWMFDfw')
    model = cloudpss.Model.fetch('model/wangdk23/IEEE39')#set a basic template to copy from
    base_path="./data/ts_data_ieee39"
    #ts_data_path="./sample/628ieee3/ieee-3.cloudpss.DAT"
    #ts_data_path="./sample/628ieee9/ieee-9.cloudpss.DAT"
    #ts_data_path="./sample/628ieee39/ieee-39.cloudpss.DAT"
    ts_data_path="./sample/628ieee118/ieee-118.cloudpss.DAT"
    model=construct_cloudpss_model(ts_data_path=ts_data_path,model=model)
    #compare_powerflow(ts_data_path=ts_data_path,model=model)
    process_all_scenarios(base_path,model)