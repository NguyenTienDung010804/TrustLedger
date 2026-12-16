import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import { BookOpen, ShieldCheck, KeyRound, Bot, Camera, FileUp, BadgeCheck, Clock, Eye, Undo2, ArrowRight, Store, Landmark, Check, Sparkles } from 'lucide-react'
import Logo from '../components/Logo'

const Section = ({ id, eyebrow, title, sub, children, className = '' }: { id?: string; eyebrow?: string; title?: string; sub?: string; children: React.ReactNode; className?: string }) => (
  <section id={id} className={`scroll-mt-20 py-20 md:py-28 ${className}`}>
    <div className="max-w-6xl mx-auto px-4 md:px-6">
      {title && <div className="max-w-2xl mb-12">{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h2 className="mt-2 text-3xl md:text-4xl font-semibold tracking-tight text-deep">{title}</h2>{sub && <p className="mt-3 text-slate-600 text-lg">{sub}</p>}</div>}
      {children}
    </div>
  </section>
)

function Spark({ className = '' }: { className?: string }) {
  const pts = [12, 18, 15, 24, 22, 30, 28, 36, 34, 42, 40, 48]
  const d = pts.map((v, i) => `${i ? 'L' : 'M'}${i * 20} ${56 - v}`).join(' ')
  return (
    <svg viewBox="0 0 220 60" className={className} aria-hidden>
      <defs><linearGradient id="spk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#fff" stopOpacity=".45" /><stop offset="1" stopColor="#fff" stopOpacity="0" /></linearGradient></defs>
      <path d={`${d} L220 60 L0 60Z`} fill="url(#spk)" /><path d={d} fill="none" stroke="#fff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

function ProductPreview() {
  return (
    <div className="relative mx-auto w-full max-w-md">
      <div className="absolute -inset-6 bg-gradient-to-tr from-accent/30 via-primary/20 to-transparent blur-3xl rounded-full" aria-hidden />
      <div className="relative rounded-3xl p-6 text-white bg-gradient-to-br from-deep via-primary to-accent shadow-2xl ring-1 ring-white/20">
        <div className="flex justify-between items-start">
          <div><p className="text-[11px] tracking-wider opacity-80">HỘ CHIẾU TÍN DỤNG</p><p className="text-lg font-semibold mt-1">Quán cà phê Mộc</p><p className="text-xs opacity-80">Dịch vụ ăn uống · 12 tháng dữ liệu</p></div>
          <span className="h-14 w-14 rounded-2xl bg-emerald-600 grid place-items-center text-3xl font-bold ring-2 ring-white/40">A</span>
        </div>
        <div className="mt-5 flex items-end justify-between gap-4">
          <div><p className="text-xs opacity-75">Điểm tín dụng</p><p className="text-4xl font-bold tabular-nums">82<span className="text-base font-medium opacity-70">/100</span></p></div>
          <Spark className="h-14 w-40" />
        </div>
        <div className="mt-4 rounded-2xl bg-white/15 p-3"><p className="text-xs opacity-80">Hạn mức đề xuất</p><p className="text-2xl font-bold tabular-nums">350.000.000 ₫</p></div>
      </div>
      <div className="relative -mt-4 ml-auto mr-4 w-fit flex items-center gap-2 rounded-full bg-white px-3.5 py-2 text-xs font-medium text-slate-700 shadow-lg ring-1 ring-slate-200">
        <span className="h-2 w-2 rounded-full bg-emerald-500" />Đã chia sẻ với Ngân hàng Xanh · còn 87 ngày
      </div>
    </div>
  )
}

const steps = [
  { i: FileUp, t: 'Nhập liệu', d: 'Tải sao kê CSV/Excel hoặc chụp ảnh hóa đơn. AI đọc và phân loại giúp bạn.' },
  { i: BadgeCheck, t: 'Chấm điểm', d: 'Dòng tiền thật được tổng hợp thành hộ chiếu tín dụng với điểm, hạng và hạn mức.' },
  { i: KeyRound, t: 'Chia sẻ có thời hạn', d: 'Chọn ngân hàng, chọn dữ liệu, chọn thời hạn tối đa 180 ngày. Thu hồi bất cứ lúc nào.' },
]

export default function Landing() {
  useEffect(() => { document.title = 'TrustLedger – Sổ sách số & hộ chiếu tín dụng cho hộ kinh doanh' }, [])
  return (
    <div className="min-h-screen bg-white text-slate-900">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 btn btn-primary">Bỏ qua tới nội dung</a>
      <header className="sticky top-0 z-30 bg-white/80 backdrop-blur border-b border-slate-200/70">
        <div className="max-w-6xl mx-auto flex items-center justify-between gap-4 px-4 md:px-6 h-16">
          <Link to="/" aria-label="TrustLedger"><Logo size={32} text /></Link>
          <nav aria-label="Trang chủ" className="hidden md:flex gap-7 text-sm font-medium text-slate-600">
            <a href="#tinh-nang" className="hover:text-primary">Tính năng</a><a href="#cach-hoat-dong" className="hover:text-primary">Cách hoạt động</a><a href="#bao-mat" className="hover:text-primary">Bảo mật</a>
          </nav>
          <div className="flex gap-2"><Link to="/login" className="btn btn-ghost !py-2">Đăng nhập</Link><Link to="/register" className="btn btn-primary !py-2 hidden sm:inline-flex">Bắt đầu miễn phí</Link></div>
        </div>
      </header>

      <main id="main">
        <section className="relative overflow-hidden bg-gradient-to-b from-blue-50/70 to-white">
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_80%_10%,rgba(6,182,212,.12),transparent_45%)]" aria-hidden />
          <div className="relative max-w-6xl mx-auto px-4 md:px-6 pt-14 pb-20 md:pt-24 md:pb-28 grid md:grid-cols-2 gap-12 items-center">
            <div>
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white ring-1 ring-blue-100 text-primary text-xs font-semibold shadow-sm"><Sparkles size={14} />Dành cho hộ kinh doanh Việt Nam</span>
              <h1 className="mt-5 text-5xl md:text-6xl font-semibold tracking-tight text-deep leading-[1.05]">Sổ sách gọn,<br /><span className="bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">vay vốn dễ.</span></h1>
              <p className="mt-5 text-lg text-slate-600 max-w-lg">Ghi sổ tự động từ giao dịch hằng ngày, chấm điểm tín dụng từ dòng tiền thật và chia sẻ với ngân hàng chỉ khi bạn đồng ý.</p>
              <div className="mt-8 flex flex-wrap gap-3">
                <Link to="/register" className="btn btn-primary !px-6 !py-3 text-base">Bắt đầu miễn phí<ArrowRight size={18} /></Link>
                <Link to="/login#demo" className="btn btn-ghost !px-6 !py-3 text-base">Xem demo 1 chạm</Link>
              </div>
              <ul className="mt-6 flex flex-wrap gap-x-5 gap-y-2 text-sm text-slate-600">{['Không cần thẻ', 'Dữ liệu thuộc về bạn', 'Thu hồi bất cứ lúc nào'].map(t => <li key={t} className="flex items-center gap-1.5"><Check size={16} className="text-emerald-600" />{t}</li>)}</ul>
            </div>
            <ProductPreview />
          </div>
        </section>

        <div className="border-y border-slate-200 bg-slate-50/60">
          <dl className="max-w-6xl mx-auto px-4 md:px-6 py-8 grid grid-cols-1 sm:grid-cols-3 gap-6 text-center">
            {[['5 triệu+', 'hộ kinh doanh cần sổ sách số'], ['≤ 180 ngày', 'mỗi lần chia sẻ, tự hết hạn'], ['S1a · S2a', 'sổ sách hộ kinh doanh, in ngay']].map(([v, l]) => (
              <div key={l}><dt className="sr-only">{l}</dt><dd className="text-2xl md:text-3xl font-semibold tracking-tight text-deep">{v}</dd><dd className="text-sm text-slate-600 mt-1">{l}</dd></div>
            ))}
          </dl>
        </div>

        <Section id="cach-hoat-dong" eyebrow="Cách hoạt động" title="Ba bước từ sổ thu chi đến khoản vay" sub="Không cần kế toán, không cần giấy tờ phức tạp.">
          <ol className="grid md:grid-cols-3 gap-6">
            {steps.map((s, i) => (
              <li key={s.t} className="card p-6 relative">
                <span className="absolute top-6 right-6 text-5xl font-semibold text-slate-100 tabular-nums" aria-hidden>0{i + 1}</span>
                <span className="h-11 w-11 rounded-xl bg-blue-50 text-primary grid place-items-center"><s.i size={22} /></span>
                <h3 className="mt-4 text-lg font-semibold text-deep">{i + 1}. {s.t}</h3><p className="mt-2 text-slate-600 text-sm leading-relaxed">{s.d}</p>
              </li>
            ))}
          </ol>
        </Section>

        <Section id="tinh-nang" eyebrow="Tính năng" title="Mọi thứ hộ kinh doanh cần, trong một ứng dụng" className="bg-slate-50/60">
          <div className="grid md:grid-cols-3 gap-4 md:auto-rows-[minmax(220px,auto)]">
            <div className="card p-6 md:col-span-2 flex flex-col md:flex-row gap-6 overflow-hidden">
              <div className="flex-1"><span className="h-10 w-10 rounded-xl bg-blue-50 text-primary grid place-items-center"><BookOpen size={20} /></span><h3 className="mt-4 text-lg font-semibold text-deep">Sổ sách tự động</h3><p className="mt-2 text-sm text-slate-600">Nhập file hoặc chụp ảnh, hệ thống tự phân loại và lập sổ S1a/S2a, tính sẵn thuế GTGT và TNCN.</p></div>
              <div className="flex-1 rounded-2xl bg-slate-50 ring-1 ring-slate-200 p-3 text-xs space-y-2" aria-hidden>
                {[['Bán hàng', '+1.500.000', 'text-emerald-700'], ['Mua nguyên liệu', '−450.000', 'text-rose-700'], ['Bán hàng', '+2.300.000', 'text-emerald-700'], ['Thuê mặt bằng', '−3.000.000', 'text-rose-700']].map(([l, v, c], i) => (
                  <div key={i} className="flex items-center justify-between rounded-lg bg-white px-3 py-2 ring-1 ring-slate-100"><span className="text-slate-700">{l}</span><span className={`font-semibold tabular-nums ${c}`}>{v} ₫</span></div>
                ))}
              </div>
            </div>
            <div className="card p-6"><span className="h-10 w-10 rounded-xl bg-cyan-50 text-cyan-700 grid place-items-center"><Camera size={20} /></span><h3 className="mt-4 text-lg font-semibold text-deep">Chụp ảnh là xong</h3><p className="mt-2 text-sm text-slate-600">AI đọc hóa đơn viết tay, bạn chỉ cần kiểm tra và lưu.</p></div>
            <div className="card p-6"><span className="h-10 w-10 rounded-xl bg-violet-50 text-violet-700 grid place-items-center"><Bot size={20} /></span><h3 className="mt-4 text-lg font-semibold text-deep">Trợ lý AI</h3><p className="mt-2 text-sm text-slate-600">Hỏi về doanh thu, thuế, dòng tiền bằng tiếng Việt, trả lời từ chính số liệu của bạn.</p></div>
            <div className="card p-6 md:col-span-2 flex flex-col md:flex-row gap-6 items-center">
              <div className="flex-1"><span className="h-10 w-10 rounded-xl bg-emerald-50 text-emerald-700 grid place-items-center"><ShieldCheck size={20} /></span><h3 className="mt-4 text-lg font-semibold text-deep">Hộ chiếu tín dụng</h3><p className="mt-2 text-sm text-slate-600">Điểm, hạng và hạn mức đề xuất từ dòng tiền thật, kèm lý do rõ ràng và thử khả năng trả nợ (DSCR).</p></div>
              <div className="flex-1 w-full rounded-2xl bg-slate-50 ring-1 ring-slate-200 p-4" aria-hidden>
                {[['Dòng tiền ổn định', 86], ['Tăng trưởng', 72], ['Chứng từ đầy đủ', 91]].map(([l, v]) => (
                  <div key={l as string} className="mb-3 last:mb-0"><div className="flex justify-between text-xs"><span className="text-slate-700">{l}</span><span className="text-slate-500 tabular-nums">{v}</span></div><div className="h-2 mt-1 rounded-full bg-slate-200"><div className="h-full rounded-full bg-gradient-to-r from-accent to-primary" style={{ width: `${v}%` }} /></div></div>
                ))}
              </div>
            </div>
          </div>
        </Section>

        <Section id="bao-mat" eyebrow="Bảo mật & quyền riêng tư" title="Dữ liệu của bạn, bạn quyết định" sub="Ngân hàng không thể xem gì nếu bạn chưa đồng ý.">
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              { i: KeyRound, t: 'Chỉ khi đồng ý', d: 'Mỗi lần chia sẻ cần bạn cấp quyền rõ ràng.' },
              { i: Undo2, t: 'Thu hồi tức thì', d: 'Một chạm là ngân hàng mất quyền xem ngay.' },
              { i: Clock, t: 'Tự hết hạn', d: 'Quyền chia sẻ tối đa 180 ngày rồi tự đóng.' },
              { i: Eye, t: 'Đúng phạm vi', d: 'Ngân hàng chỉ thấy phần dữ liệu bạn chọn.' },
            ].map(f => <div key={f.t} className="rounded-2xl p-5 ring-1 ring-slate-200"><f.i size={22} className="text-primary" /><h3 className="mt-3 font-semibold text-deep">{f.t}</h3><p className="mt-1 text-sm text-slate-600">{f.d}</p></div>)}
          </div>
        </Section>

        <Section eyebrow="Giá trị" title="Có lợi cho cả hai phía" className="bg-slate-50/60">
          <div className="grid md:grid-cols-2 gap-4">
            {[
              { i: Store, t: 'Cho hộ kinh doanh', c: 'bg-blue-50 text-primary', pts: ['Sổ sách đúng mẫu, không cần kế toán', 'Biết trước ngày thiếu tiền', 'Hồ sơ vay vốn có sẵn, minh bạch'] },
              { i: Landmark, t: 'Cho ngân hàng', c: 'bg-emerald-50 text-emerald-700', pts: ['Dữ liệu dòng tiền thật, có độ tin cậy', 'Thẩm định nhanh, in memo một chạm', 'Tuân thủ đồng ý của khách hàng'] },
            ].map(v => (
              <div key={v.t} className="card p-7"><span className={`h-11 w-11 rounded-xl grid place-items-center ${v.c}`}><v.i size={22} /></span><h3 className="mt-4 text-xl font-semibold text-deep">{v.t}</h3>
                <ul className="mt-4 space-y-2.5">{v.pts.map(p => <li key={p} className="flex gap-2 text-slate-700"><Check size={18} className="text-emerald-600 shrink-0 mt-0.5" />{p}</li>)}</ul></div>
            ))}
          </div>
        </Section>

        <section className="px-4 md:px-6 py-20">
          <div className="max-w-6xl mx-auto rounded-3xl bg-gradient-to-br from-deep via-primary to-accent px-6 py-14 md:px-14 text-white text-center shadow-xl">
            <h2 className="text-3xl md:text-4xl font-semibold tracking-tight">Bắt đầu ghi sổ hôm nay</h2>
            <p className="mt-3 text-blue-50 max-w-xl mx-auto">Miễn phí cho hộ kinh doanh. Thử ngay với tài khoản demo có sẵn 12 tháng dữ liệu.</p>
            <div className="mt-8 flex flex-wrap justify-center gap-3"><Link to="/register" className="btn bg-white text-deep !px-6 !py-3 hover:bg-blue-50">Bắt đầu miễn phí</Link><Link to="/login#demo" className="btn !px-6 !py-3 ring-1 ring-white/60 text-white hover:bg-white/10">Xem demo 1 chạm</Link></div>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200">
        <div className="max-w-6xl mx-auto px-4 md:px-6 py-12 grid grid-cols-2 md:grid-cols-4 gap-8 text-sm">
          <div className="col-span-2 md:col-span-1"><Logo size={28} text /><p className="mt-3 text-slate-600">Sổ sách số và hộ chiếu tín dụng cho hộ kinh doanh.</p></div>
          <div><p className="font-semibold text-slate-900">Sản phẩm</p><ul className="mt-3 space-y-2 text-slate-600"><li><a href="#tinh-nang" className="hover:text-primary">Tính năng</a></li><li><a href="#cach-hoat-dong" className="hover:text-primary">Cách hoạt động</a></li><li><Link to="/login#demo" className="hover:text-primary">Dùng thử</Link></li></ul></div>
          <div><p className="font-semibold text-slate-900">Pháp lý</p><ul className="mt-3 space-y-2 text-slate-600"><li><a href="#bao-mat" className="hover:text-primary">Điều khoản</a></li><li><a href="#bao-mat" className="hover:text-primary">Quyền riêng tư</a></li></ul></div>
          <div><p className="font-semibold text-slate-900">Liên hệ</p><ul className="mt-3 space-y-2 text-slate-600"><li>Hỗ trợ hộ kinh doanh</li><li>Hợp tác ngân hàng</li></ul></div>
        </div>
        <p className="text-center text-xs text-slate-500 pb-8">© {new Date().getFullYear()} TrustLedger. Mọi quyền được bảo lưu.</p>
      </footer>
    </div>
  )
}
