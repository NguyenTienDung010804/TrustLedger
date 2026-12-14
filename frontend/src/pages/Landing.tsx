import { Link } from 'react-router-dom'
import { BookOpen, ShieldCheck, KeyRound, Bot } from 'lucide-react'
import Logo from '../components/Logo'

const feats = [
  { i: BookOpen, t: 'Sổ sách tự động', d: 'Nhập file hoặc chụp ảnh, hệ thống tự phân loại và lập sổ S1a/S2a.' },
  { i: ShieldCheck, t: 'Hộ chiếu tín dụng', d: 'Điểm tin cậy từ dòng tiền thật, giúp vay vốn dễ hơn.' },
  { i: KeyRound, t: 'Bạn nắm quyền', d: 'Chỉ chia sẻ với ngân hàng bạn chọn, thu hồi bất cứ lúc nào.' },
  { i: Bot, t: 'Trợ lý AI', d: 'Hỏi đáp về doanh thu, thuế và dòng tiền bằng tiếng Việt.' },
]

export default function Landing() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-blue-50 via-bg to-white overflow-hidden">
      <header className="max-w-6xl mx-auto flex items-center justify-between p-4 md:p-6">
        <Logo text />
        <div className="flex gap-2"><Link to="/login" className="btn btn-ghost">Đăng nhập</Link><Link to="/register" className="btn btn-primary hidden sm:inline-flex">Đăng ký</Link></div>
      </header>
      <section className="max-w-6xl mx-auto px-4 md:px-6 py-10 md:py-20 grid md:grid-cols-2 gap-10 items-center">
        <div>
          <span className="inline-block px-3 py-1 rounded-full bg-blue-100 text-primary text-xs font-semibold mb-4">Dành cho hộ kinh doanh</span>
          <h1 className="text-4xl md:text-5xl font-extrabold text-deep leading-tight">Sổ sách gọn, <span className="bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">vay vốn dễ.</span></h1>
          <p className="mt-4 text-slate-600 text-lg">TrustLedger biến giao dịch hằng ngày thành hộ chiếu tín dụng mà ngân hàng tin tưởng, chỉ khi bạn đồng ý.</p>
          <div className="mt-6 flex flex-wrap gap-3"><Link to="/register" className="btn btn-primary !px-6 !py-3">Bắt đầu miễn phí</Link><Link to="/login" className="btn btn-ghost !px-6 !py-3">Dùng thử tài khoản demo</Link></div>
        </div>
        <div className="flex justify-center"><div className="floaty relative"><div className="absolute inset-0 bg-accent/30 blur-3xl rounded-full" /><div className="relative"><Logo size={240} /></div></div></div>
      </section>
      <section className="max-w-6xl mx-auto px-4 md:px-6 pb-16 grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {feats.map(f => (
          <div key={f.t} className="glass rounded-2xl p-5"><div className="h-10 w-10 rounded-xl bg-gradient-to-br from-primary to-accent grid place-items-center text-white mb-3"><f.i size={20} /></div><h3 className="font-semibold text-deep">{f.t}</h3><p className="text-sm text-slate-600 mt-1">{f.d}</p></div>
        ))}
      </section>
      <footer className="text-center text-xs text-slate-400 pb-8">© TrustLedger</footer>
    </div>
  )
}
