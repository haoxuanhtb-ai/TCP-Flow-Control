"""T5. Mô hình đối chiếu độc lập, Python 3. Không yêu cầu Tkinter hay mạng.
Chạy bằng python3 kiem_chung.py. CSV được ghi cạnh tệp chương trình.
Không dùng tùy chọn -O vì phép kiểm tra sử dụng assert.
"""
from pathlib import Path
import csv

OUT = Path(__file__).resolve().parent
# C, P, V, thời gian, số probe, tồn cuối, rwnd cuối, rwnd nhỏ nhất, thời điểm probe.
CASES = [(1000,100,100,30,0,400,600,600,[]),
         (1000,400,100,25,2,900,100,0,[6,8]),
         (1000,400,50,45,2,950,50,0,[6,8]),
         (500,400,100,30,2,400,100,0,[6,8]),
         (2000,400,100,15,1,1900,100,0,[8])]
def write(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def model(C, P, V, N=3000, loss=False, probing=True, stop=None):
    """Ngoài phép thử mất cập nhật, W luôn là chỗ trống đầu bước.
    loss=True mô phỏng mất cập nhật sau đọc ở t=8 và tạm dừng đọc t=9..12.
    """
    if min(C,P,V,N) <= 0:
        raise ValueError('C, P, V và N phải dương')
    R = L = B = t = timer = 0
    W = C
    while R < N and (stop is None or t < stop):
        t += 1
        W0, B0, R0 = W, B, R
        timer = 0 if W0 else timer + 1
        probe = probing and timer == 2
        if probe:
            timer = 0
        S = min(P, N-R, W0)
        R += S
        B += S
        if S or probe:
            W = C-B
        W1 = W
        paused = 4 <= t <= 7 or (loss and 9 <= t <= 12)
        D = 0 if paused else min(V, B)
        B -= D
        L += D
        dropped = loss and t == 8 and D > 0
        if D and not dropped:
            W = C-B
        ack = 1+R
        assert 0 <= S <= min(P,N-R0,W0) and B0+S <= C
        assert W0 > 0 or S == 0
        assert 0 <= B <= C and R-L == B and 0 <= L <= R <= N
        assert 0 <= W <= C-B and (loss or B+W == C)
        assert ack-(R0+1) == S and (not paused or D == 0)
        yield dict(t=t,B_start=B0,W_start=W0,S=S,probe=int(probe),
                   W_before_read=W1,D=D,B=B,free=C-B,W_end=W,ACK=ack,
                   R=R,L=L,Q=N-R,lost_update=int(dropped))

def main():
    if not __debug__:
        raise RuntimeError('Chạy lại không dùng -O')
    rows, summary = [], []
    for i,(c,p,v,T,k,b,w,m,pt) in enumerate(CASES,1):
        run = list(model(c,p,v))
        end = run[-1]
        probes = [r['t'] for r in run if r['probe']]
        assert (len(run),len(probes),end['B'],end['W_end'],
                min(r['W_end'] for r in run),probes,end['ACK']) == (T,k,b,w,m,pt,3001)
        assert sum(r['S'] for r in run) == 3000
        if i == 2:
            assert [r['S'] for r in run[:9]] == [400,400,400,100,0,0,0,0,100]
            assert (run[7]['W_before_read'],run[7]['W_end'],run[7]['ACK']) == (0,100,1301)
        rows.extend(dict(KB=i,**r) for r in run)
        summary.append(dict(KB=i,C=c,P=p,V=v,N=3000,T=T,probes=k,B=b,W=w,
                            L=end['L'],G=round(3000/T,4),T_read_est=T+(b+v-1)//v))
    assert len(rows)==145
    write('nhat_ky_145_buoc.csv',rows)
    write('tong_hop.csv',summary)
    print('KB1..KB5: khớp 5 cấu hình, 145 bước tính lại.')
    sweep=[]
    for c in [500,1000,1500,1900,2000,2100,2101,2499,2500,2501,2600,2700,3000]:
        a=list(model(c,400,100))
        z=[r['t'] for r in a if r['W_end']==0]
        sweep.append(dict(C=c,W7=a[6]['W_end'],S8=a[7]['S'],first_zero=min(z,default=''),
                          zero_steps=len(z),probes=sum(r['probe'] for r in a),T=len(a),B=a[-1]['B']))
        assert bool(z)==(c<=2500)
    write('nguong_bo_dem.csv',sweep)
    print('Đã kiểm tra 13 dung lượng bộ đệm.')
    loss_rows=[]
    for enable,expected in [(True,11),(False,14)]:
        a=list(model(1000,400,100,loss=True,probing=enable,stop=14))
        assert next(r['t'] for r in a if r['t']>=8 and r['S'])==expected
        loss_rows.extend(dict(probing=int(enable),**r) for r in a)
    write('mat_cap_nhat.csv',loss_rows)
    print('Mất cập nhật: gửi lại dữ liệu mới ở giây 11 khi thăm dò, giây 14 nếu tắt.')
    # Trường hợp biên: tệp nhỏ, bên đọc nhanh, gói cuối lẻ, bộ đệm nhỏ, đầu vào sai.
    assert list(model(1000,400,100,80))[-1]['B']==0
    assert list(model(1000,100,250,300))[-1]['L']==300
    assert list(model(1000,400,100,950))[-1]['S']==150
    assert list(model(60,400,100,120))[0]['S']==60
    for n in [0,-1]:
        try:
            list(model(n,400,100))
        except ValueError:
            continue
        raise AssertionError('Không bắt được dung lượng không hợp lệ')
    print('Các phép kiểm tra biên đều đạt.')
if __name__=='__main__':
    main()
