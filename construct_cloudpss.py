import cloudpss
from cloudpss.model.implements.component import Component
import os
from read_DAT import Bus,Generator,Transformer,Load,ACLine, read_ts
def construct_cloudpss_model(ts_data_path: str,model:cloudpss.Model)->cloudpss.Model:
    model.name = "Psops to Cloudpss"
    model_rid = model.rid+"_TEST"
    model.rid=model_rid
    model.description="auto generated model for simulation"
    try:
        cloudpss.Model.create(model)
    except Exception as e:
        print(e)#usually name collision
    model=cloudpss.Model.fetch(model_rid)
    all_comps=model.getAllComponents()#hash consists of id
    itr_comps=[]
    for component_id in all_comps:
        itr_comps.append(component_id)
    for component_id in itr_comps:
        model.removeComponent(component_id)
    model.save()#blank model

    s_base,freq_base,Eps,buses,aclines,transformers,generators,loads=read_ts(ts_data_path)
    model.jobs[0]['args']['Tolerance']=Eps
    for idx, bus in enumerate(buses):
        model.addComponent(
            definition='model/CloudPSS/_newBus_3p',
            label=f'{'_newBus_3p-'+bus.bus_name}',#TODO change all lables to name
            args={
                'Name':bus.bus_name,
                'Freq': freq_base,
                'RampingTime':1/freq_base*3,
                'Theta':0,
                'V':1.0,
                'VBase':bus.vbase#degree
            },
            pins={
                '0': bus.bus_name
            },
            canvas='canvas_0',
            position={'x': 0, 'y': idx*50},
            size={'width': 50, 'height': 30}
                )
    for idx, acline in enumerate(aclines):
        if acline.bus_i.bus_name==acline.bus_j.bus_name:#shunt LC 
            model.addComponent(
                definition='model/CloudPSS/_newShuntLC_3p',
                label=f'_newShuntLC_3p-{acline.bus_i.bus_name}',
                args={
                    'Name':f'ShuntLC-{acline.bus_i.bus_name}',
                    'freq': freq_base,
                    'v': acline.bus_i.vbase,
                    's': 1/acline.x*s_base
                },
                pins={
                    '0': acline.bus_i.bus_name
                },
                canvas='canvas_0',
                position={'x': 100*6, 'y': idx*50},
                size={'width': 50, 'height': 50}
                    )
        else:
            model.addComponent(
                definition='model/CloudPSS/TransmissionLine',
                label=f'TLine_3p-{acline.bus_i.bus_name}-{acline.bus_j.bus_name}',
                args={
                    'Name':acline.acline_name,
                    'Freq': freq_base,
                    'Length': acline.length,
                    'ParamFormat':0,
                    'Zero':1,
                    'ModelType':0,
                    'Vbase':acline.bus_i.vbase,#degree
                    'Sbase':s_base,
                    'R1pu':acline.r,
                    'X1pu':acline.x,
                    'B1pu':acline.b,
                    'R0pu':acline.r0,
                    'X0pu':acline.x0,
                    'B0pu':acline.b0,
                    'LongLineCorrection':1,
                    'Zero':0
                },
                pins={
                    '0': acline.bus_i.bus_name,
                    '1':acline.bus_j.bus_name
                },
                canvas='canvas_0',
                position={'x': 100*1, 'y': idx*50},
                size={'width': 50, 'height': 20}
                    )
    for idx, transformer in enumerate(transformers):
        model.addComponent(
            definition='model/CloudPSS/_newTransformer_3p2w',
            label=f'newTransformer_3p2w-{transformer.bus_i.bus_name}-{transformer.bus_j.bus_name}',
            args={
                'Name':transformer.transformer_name,
                'Tmva':s_base,
                'V1':transformer.bus_j.vbase*transformer.TK,#counter intuitive, see https://kb.cloudpss.net/documents/software/ieslab/heuristic-planning-suite/component-library/power-distribution/ac-transformer/ for reference
                'V2':transformer.bus_i.vbase,
                'f':freq_base,
                'YD1':0,
                'YD2':0,
                'Rn1':0.01,
                'Rn2':0.01,
                'Xl':transformer.X_T,
                'Rl':transformer.R_T,
                'Gm':transformer.G_M,
                'Im1':transformer.B_M*100 if transformer.B_M>=1e-5 else 1e-3
            },
            pins={
                '0': transformer.bus_j.bus_name,
                '1':transformer.bus_i.bus_name
            },
            canvas='canvas_0',
            position={'x': 100*2, 'y': idx*50},
            size={'width': 50, 'height': 30}
                )
    for idx, generator in enumerate(generators):
        model.addComponent(
            definition='model/CloudPSS/SyncGeneratorRouter',
            label=f'SyncGen-{generator.gen_bus.bus_name}',
            args={
                'Name':generator.gen_name,
                'P':4,
                'Smva':generator.S_rated,
                'V':generator.gen_bus.vbase/(3)**(1/2),#line_voltage
                'freq':freq_base,
                'R0':1e6,
                'ParamType':0,
                'ModelType':1,
                #Rotor Equatioin
                'Control':1,
                'Tj':generator.Tj,
                #Initial Condition
                'StartupType':2,
                'RampingTime':1/freq_base*3,
                'V_mag':generator.V0,
                'V_ph':generator.ang,
                'AP':generator.Pg*s_base,#will be modified by PF result
                'RP':generator.Qg*s_base,#same as above
                'source_resistance':1e-5,
                's2m':"@S2M",
                'l2n':"@L2N",
                #Power Flow
                'BusType':generator.type,
                'pf_P':generator.Pg*s_base,
                'pf_Q':generator.Qg*s_base,
                'pf_V':generator.V0,
                'pf_Theta':generator.ang,
                'pf_Vmin':0.001,
                'pf_Vmax':10,
                'pf_Qmin':generator.Qmin*s_base,
                'pf_Qmax':generator.Qmax*s_base,

                'Ef0_o':'#'+generator.gen_name+'.Ef0',
                'Tm0_o':'#'+generator.gen_name+'.Tm0',
                'wr_o':'#'+generator.gen_name+'.wr',
                'loadangle_o':'#'+generator.gen_name+'.LA',
                'loadangle_so':'#'+generator.gen_name+'.WA',
                'VT_o':'#'+generator.gen_name+'.VT',
                'IT_o':'#'+generator.gen_name+'.IT',
                'IT_inst':'#'+generator.gen_name+'.Ib'
                
            },
            pins={
                '0': generator.gen_bus.bus_name,
                #'1':generator.gen_name+".wr",
                '2':'#'+generator.gen_name+".Tm0",
                #'3':generator.gen_name+".Te",
                '4':'#'+generator.gen_name+".Ef0",
                #'5':generator.gen_name+".If"
            },
            canvas='canvas_0',
            position={'x': 100*3, 'y': idx*50},
            size={'width': 50, 'height': 50}
                )
        '''model.addComponent(
            definition='model/CloudPSS/_EXST1_PTI',
            label=f'EXST1_PTI-{idx+1}',
            args={
                'Name':load.load_name,
                'v':load.load_bus.vbase,
                'f':freq_base,
                'p':load.Pl*s_base,
                'q':load.Ql*s_base,
                'NP':0,
                'NQ':0,
                'KPF':0,
                'KQF':0,
                'Vi':1.0
            },
            pins={
                '0': load.load_bus.bus_name
            },
            canvas='canvas_0',
            position=None,
            size=None
                )'''
    for idx, load in enumerate(loads):
        model.addComponent(
            definition='model/CloudPSS/_newExpLoad_3p',
            label=f'newExpLoad-{load.load_bus.bus_no}',
            args={
                'Name':load.load_name,
                'v':load.load_bus.vbase,
                'f':freq_base,
                'p':load.Pl*s_base,
                'q':load.Ql*s_base,
                'NP':0,
                'NQ':0,
                'KPF':0,
                'KQF':0,
                'Vi':1.0
            },
            pins={
                '0': load.load_bus.bus_name
            },
            canvas='canvas_0',
            position={'x': 100*4, 'y': idx*50},
            size={'width': 50, 'height': 50}
                )
    model.addComponent(
            definition='model/CloudPSS/_newStepGen',
            label=f'newStepGen-L2N',
            args={
                'V0':0,
                'V1':1,
                'Time':1,
            },
            pins={
                '0': '@L2N'
            },
            canvas='canvas_0',
            position={'x': 100*5, 'y': 0*50},
            size={'width': 50, 'height': 50}
                )
    model.addComponent(
            definition='model/CloudPSS/_newStepGen',
            label=f'newStepGen-S2M',
            args={
                'V0':0,
                'V1':1,
                'Time':0.5,
            },
            pins={
                '0': '@S2M'
            },
            canvas='canvas_0',
            position={'x': 100*5, 'y': 1*50},
            size={'width': 50, 'height': 50}
                )
    model.save()
    return model
        
if __name__ == '__main__':#only be used for tests
    os.environ['CLOUDPSS_API_URL'] = 'https://cloudpss.net/'
    cloudpss.setToken('eyJhbGciOiJFUzI1NiIsInR5cCI6IkpXVCJ9.eyJpZCI6MTE1MDEsInVzZXJuYW1lIjoid2FuZ2RrMjMiLCJzY29wZXMiOlsibW9kZWw6OTgzNjciLCJmdW5jdGlvbjo5ODM2NyIsImFwcGxpY2F0aW9uOjMyODMxIl0sInJvbGVzIjpbIndhbmdkazIzIl0sInR5cGUiOiJhcHBseSIsImV4cCI6MTc4MDMwMjczNywibm90ZSI6InRzX2VtdF9wYXJzZXIiLCJpYXQiOjE3NjQ3NTA3Mzd9.EyTVg9U2j9PodugSLO1LWkJ1s9fFtJu2uQZ9Xzz1Y2JDQwDueTWwy0YuMGxX2Ndc-DbfSY9yMG7DQ23tWMFDfw')
    data_path="./sample/628ieee9/ieee-9.cloudpss.DAT"
    model = cloudpss.Model.fetch('model/wangdk23/IEEE39')
    construct_cloudpss_model(data_path,model)