from typing import List,Tuple

class Bus:
    def __init__(self):
        self.bus_name='invalid'
        pass
    def __init__(self,bus_name:str,vbase:float,area:int,vmax:float,vmin:float,cb1:float,cb3:float):
        self.bus_name=bus_name
        _,self.bus_no=bus_name.split('-')#might not be valid. Valid iff BUS-XX where XX denotes a number
        self.vbase=vbase
        self.area=area
        self.vmax=vmax
        self.vmin=vmin
        self.cb1=cb1
        self.cb3=cb3
        pass
class ACLine:
#    def __init__(self,bus_i:Bus,bus_j:Bus,No:int,R:float,X:float,B_2:float,F_T:int,
#                 type:int,PL:int,CB:int,CL:int,VQP:float,LIM:float,TC:int,SC:int,TPar:int):
    def __init__(self,bus_i:Bus,bus_j:Bus,R:float,X:float,B_2:float,R0:float=None,X0:float=None,B0_2:float=None):
        self.bus_i=bus_i
        self.bus_j=bus_j
        self.acline_name="line-"+bus_i.bus_name+"-"+bus_j.bus_name
        self.length=1.0
        self.r=R if R!=None else 0.0
        self.x=X if X!=None else 0.0
        self.b=B_2*2 if B_2!=None else 0.0
        self.r0=R0 if R0!=None else 0.0
        self.x0=X0 if X0!=None else 0.0
        self.b0=B0_2*2 if B0_2!=None else 0.0
        pass
    def init_transient(self,R0:float,X0:float,B0_2:float):
        self.r0=R0 if R0!=None else 0.0
        self.x0=X0 if X0!=None else 0.0
        self.b0=B0_2*2 if B0_2!=None else 0.0
class Transformer:
    #def __init__(self,bus_i:Bus,bus_j:Bus,No:int,R:float,X:float,TK:float,RM:float,XM:float):
    def __init__(self,bus_i:Bus,bus_j:Bus,R,X,RM,XM,TK):
        self.bus_i=bus_i#you can get i_vbase here
        self.bus_j=bus_j
        self.transformer_name="transformer-"+bus_i.bus_name+"-"+bus_j.bus_name
        self.X_T=X if X!=None else 0.0
        self.R_T=R if R!=None else 0.0
        if RM==None and XM==None:
            self.G_M=0.0
            self.B_M=0.0
        elif RM==None and XM!=None:
            self.G_M=0
            self.B_M=1/XM
        elif RM!=None and XM==None:
            self.G_M=1/RM
            self.B_M=0
        else:
            self.G_M=RM/(RM**2+XM**2)
            self.B_M=XM/(RM**2+XM**2)
        self.TK=TK
class Generator:
    def __init__(self,gen_bus:Bus,type:int,Pg:float,Qg:float,V0:float,ang:float,
                 Qmax:float,Qmin:float,Pmax:float,Pmin:float,
                 GEN_model:int=None,GEN_parameter:int=None,
                 AVR_model:int=None,AVR_parameter:int=None,
                 GOV_model:int=None,GOV_parameter:int=None,
                 PSS_model:int=None,PSS_parameter:int=None,
                 XDP:float=None,XDPP:float=None,X2:float=None,Tj:float=None,
                 S_rated:float=None,P_rated:float=None):
        self.gen_bus=gen_bus
        self.gen_name="Gen"+gen_bus.bus_name
        if type==0:
            self.type=2#Slack
        elif type==1 or type==-3:
            self.type=0#PQ
        elif type==-1 or type==-2:
            self.type=1#PV
        self.Pg=Pg if Pg!=None else 0.0
        self.Qg=Qg if Qg!=None else 0.0
        self.V0=V0
        self.ang=ang
        self.Qmax=Qmax if Qmax!=0 else 9999
        self.Qmin=Qmin if Qmin!=0 else -9999
        self.Pmax=Pmax if Pmax!=0 else 9999
        self.Pmin=Pmin if Pmin!=0 else -9999
        self.GEN_model = GEN_model if GEN_model is not None else 0
        self.GEN_parameter = GEN_parameter if GEN_parameter is not None else 0
        self.AVR_model = AVR_model if AVR_model is not None else 0
        self.AVR_parameter = AVR_parameter if AVR_parameter is not None else 0
        self.GOV_model = GOV_model if GOV_model is not None else 0
        self.GOV_parameter = GOV_parameter if GOV_parameter is not None else 0
        self.PSS_model = PSS_model if PSS_model is not None else 0
        self.PSS_parameter = PSS_parameter if PSS_parameter is not None else 0
        self.XDP = XDP if XDP is not None else 0.0
        self.XDPP = XDPP if XDPP is not None else 0.0
        self.X2 = X2 if X2 is not None else 0.0
        self.Tj = Tj if Tj is not None else 0.0
        self.S_rated = S_rated if S_rated is not None else 0.0
        self.P_rated = P_rated if P_rated is not None else 0.0
        pass
    def init_transient(self,GEN_model:int,GEN_parameter:int,
                 AVR_model:int,AVR_parameter:int,
                 GOV_model:int,GOV_parameter:int,
                 PSS_model:int,PSS_parameter:int,
                 S_rated:float,P_rated:float,
                 XDP:float,XDPP:float,X2:float,Tj:float):
        self.GEN_model = GEN_model if GEN_model is not None else 0
        self.GEN_parameter = GEN_parameter if GEN_parameter is not None else 0
        self.AVR_model = AVR_model if AVR_model is not None else 0
        self.AVR_parameter = AVR_parameter if AVR_parameter is not None else 0
        self.GOV_model = GOV_model if GOV_model is not None else 0
        self.GOV_parameter = GOV_parameter if GOV_parameter is not None else 0
        self.PSS_model = PSS_model if PSS_model is not None else 0
        self.PSS_parameter = PSS_parameter if PSS_parameter is not None else 0

        self.XDP = XDP if XDP is not None else 0.0#below 4 are valid iff above models are invalid
        self.XDPP = XDPP if XDPP is not None else 0.0#
        self.X2 = X2 if X2 is not None else 0.0#
        self.Tj = Tj if Tj is not None else 0.0#

        self.S_rated = S_rated if S_rated is not None else 0.0
        self.P_rated = P_rated if P_rated is not None else 0.0
class Load:
    def __init__(self,load_bus:Bus,type:int,Pl:float,Ql:float,V0:float,ang:float,
                 Qmax:float,Qmin:float,Pmax:float,Pmin:float,
                 load_model:int=None,load_parameter:int=None,z_percent:float=None):
        self.load_bus=load_bus
        self.load_name="load-"+load_bus.bus_name
        self.type=type
        self.Pl=Pl if Pl !=None else 0.0
        self.Ql=Ql if Ql !=None else 0.0
        self.V0=V0 if V0!=None else 0.0
        self.ang=ang if ang!=None else 0.0
        self.Qmax=Qmax
        self.Qmin=Qmin
        self.Pmax=Pmax
        self.Pmin=Pmin
        self.load_model=load_model if load_model != None else None
        self.load_parameter=load_parameter if load_parameter != None else None
        self.z_percent=z_percent/100.0 if z_percent != None else None
        pass
    def init_transient(self,load_model:int,load_parameter:int,z_percent:float):
        self.load_model=load_model
        self.load_parameter=load_parameter
        self.z_percent=z_percent/100.0

def read_ts(ts_data_path: str) -> Tuple[float, float, float, List[Bus], List[ACLine], List[Transformer], List[Generator], List[Load]]:
    '''
    read ts data file from ts_data_path

    input:
    ts_data_path, should be specific file name

    output:
    s_base,freq_base,buses,aclines,transformers,generators,loads
    '''
    freq_base=0
    s_base=0
    Eps=0
    buses = []
    transformers=[]
    aclines=[]
    loads=[]
    generators=[]
    with open(ts_data_path, 'r', encoding='utf8') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line:
                continue
            if len(line) < 2:
                continue
            initial_mark = line[:2]
            if initial_mark == 'DE':
                continue
            
            match initial_mark:
                case '91':
                    target_len=[2,32,4,4,6,6,6,6,3,10]
                    target_digit=0
                    target=[]
                    for i in range(len(target_len)):
                        target_segment=line[target_digit:target_digit+target_len[i]].strip() if line[target_digit:target_digit+target_len[i]].strip() else None
                        target.append(target_segment)
                        target_digit=target_digit+target_len[i]
                    s_base=float(target[4])
                    freq_base=float(target[8])
                    Eps=float(target[7])
                case '0B':
                    target_len=[2,20,6,4,7,7,7,7,2]
                    target_digit=0
                    target=[]
                    for i in range(len(target_len)):
                        target_segment=line[target_digit:target_digit+target_len[i]].strip() if line[target_digit:target_digit+target_len[i]].strip() else None
                        target.append(target_segment)
                        target_digit=target_digit+target_len[i]
                    buses.append(Bus(target[1],
                                     float(target[2]),
                                     int(target[3]),
                                     float(target[4]),
                                     float(target[5]),
                                     float(target[6]),
                                     float(target[7]),
                    ))
                case '0L':
                    target_len=[2,20,20,6,7,7,7,4,2,3,20,6,6,7,3,2,3]
                    target_digit=0
                    target=[]
                    for i in range(len(target_len)):
                        target_segment=line[target_digit:target_digit+target_len[i]].strip() if line[target_digit:target_digit+target_len[i]].strip() else None
                        target.append(target_segment)
                        target_digit=target_digit+target_len[i]
                    bus_i=None
                    bus_j=None
                    for bus in buses:
                        if bus.bus_name==target[1]:
                            bus_i=bus
                        if bus.bus_name==target[2]:#sometimes busi busj are the same
                            bus_j=bus
                    aclines.append(ACLine(bus_i,
                                     bus_j,
                                     float(target[4]) if target[4]!=None else None,
                                     float(target[5]) if target[5]!=None else None,
                                     float(target[6]) if target[6]!=None else None
                    ))
                case '04':#ACline transient
                    target_len=[2,20,20,6,7,7,7,7]
                    target_digit=0
                    target=[]
                    for i in range(len(target_len)):
                        target_segment=line[target_digit:target_digit+target_len[i]].strip() if line[target_digit:target_digit+target_len[i]].strip() else None
                        target.append(target_segment)
                        target_digit=target_digit+target_len[i]
                    for line in aclines:#TODO could be faster
                        if line.bus_i.bus_name==target[1] and line.bus_j.bus_name==target[2]:#usually they match, not interchangeable
                            line.init_transient(R0=float(target[4]) if target[4] != None else None,
                                                X0=float(target[5]) if target[5]!=None else None,
                                                B0_2=float(target[6]) if target[6]!=None else None)
                case '0T':
                    target_len=[2,20,20,6,7,7,7,7,7,4,2,3,3,20,6,6,5,7,3,1,1]
                    target_digit=0
                    target=[]
                    for i in range(len(target_len)):
                        target_segment=line[target_digit:target_digit+target_len[i]].strip() if line[target_digit:target_digit+target_len[i]].strip() else None
                        target.append(target_segment)
                        target_digit=target_digit+target_len[i]
                    bus_i=None
                    bus_j=None
                    for bus in buses:
                        if bus.bus_name==target[1]:
                            bus_i=bus
                        elif bus.bus_name==target[2]:
                            bus_j=bus
                    transformers.append(Transformer(bus_i,
                                     bus_j,
                                     float(target[4]) if target[4]!=None else None,
                                     float(target[5]) if target[5]!=None else None,
                                     float(target[7]) if target[7]!=None else None,
                                     float(target[8]) if target[8]!=None else None,
                                     float(target[6])
                    ))
                case '0G':
                    target_len=[2,20,4,7,7,7,7,6,6,6,6,3,20,6,7,3]
                    target_digit=0
                    target=[]
                    for i in range(len(target_len)):
                        target_segment=line[target_digit:target_digit+target_len[i]].strip() if line[target_digit:target_digit+target_len[i]].strip() else None
                        target.append(target_segment)
                        target_digit=target_digit+target_len[i]
                    gen_bus=None
                    for bus in buses:
                        if bus.bus_name==target[1]:
                            gen_bus=bus
                    generators.append(Generator(gen_bus,
                                     int(target[2]),
                                     float(target[3]) if target[3]!=None else None,
                                     float(target[4]) if target[4]!=None else None,
                                     float(target[5]),
                                     float(target[6]),
                                     float(target[7]),
                                     float(target[8]),
                                     float(target[9]),
                                     float(target[10])
                    ))
                case '05':#generator transient
                    target_len=[2,20,3,4,3,4,3,4,3,4,7,6,6,6,6,5]
                    target_digit=0
                    target=[]
                    for i in range(len(target_len)):
                        target_segment=line[target_digit:target_digit+target_len[i]].strip() if line[target_digit:target_digit+target_len[i]].strip() else None
                        target.append(target_segment)
                        target_digit=target_digit+target_len[i]
                    for gen in generators:
                        if gen.gen_bus.bus_name==target[1]:
                            gen.init_transient(
                                     int(target[2]),
                                     int(target[3]),
                                     int(target[4]),
                                     int(target[5]),
                                     int(target[6]),
                                     int(target[7]),
                                     int(target[8]),
                                     int(target[9]),
                                     float(target[14]),#ratedS
                                     float(target[15]),#ratedP
                                     float(target[10]) if target[10]!=None else None,#XdP
                                     float(target[11]) if target[11]!=None else None,#XdPP
                                     float(target[12]) if target[12]!=None else None,
                                     float(target[13]) if target[13]!=None else None)
                
                case '0D':
                    target_len=[2,20,4,4,7,7,7,7,6,6,6,6,20,6,7]
                    target_digit=0
                    target=[]
                    for i in range(len(target_len)):
                        target_segment=line[target_digit:target_digit+target_len[i]].strip() if line[target_digit:target_digit+target_len[i]].strip() else None
                        target.append(target_segment)
                        target_digit=target_digit+target_len[i]
                    load_bus=None
                    for bus in buses:
                        if bus.bus_name==target[1]:
                            load_bus=bus
                    loads.append(Load(load_bus,
                                     int(target[3]),
                                     float(target[4]) if target[4]!=None else None,
                                     float(target[5]) if target[5]!=None else None,
                                     float(target[6])if target[6]!=None else None,
                                     float(target[7])if target[7]!=None else None,
                                     float(target[8]),
                                     float(target[9]),
                                     float(target[10]),
                                     float(target[11])
                    ))
                case '06':#load transient
                    target_len=[2,20,4,3,4,3]
                    target_digit=0
                    target=[]
                    for i in range(len(target_len)):
                        target_segment=line[target_digit:target_digit+target_len[i]].strip() if line[target_digit:target_digit+target_len[i]].strip() else None
                        target.append(target_segment)
                        target_digit=target_digit+target_len[i]
                    for load in loads:
                        if load.load_bus.bus_name==target[1]:
                            load.init_transient(
                                     int(target[3]),
                                     int(target[4]),
                                     float(target[5]),)
                case _:
                    continue
    
    return s_base,freq_base,Eps,buses,aclines,transformers,generators,loads

