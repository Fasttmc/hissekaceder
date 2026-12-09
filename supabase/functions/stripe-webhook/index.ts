// Stripe ödemelerini dinler, üyenin premium süresini otomatik ayarlar.
// Gerekli gizli değişken: STRIPE_WEBHOOK_SECRET (whsec_...). JWT doğrulaması KAPALI olmalı (Stripe çağırıyor).
import Stripe from "npm:stripe@17.7.0";
import { createClient } from "npm:@supabase/supabase-js@2";

const stripe = new Stripe("sk_kullanilmiyor", { apiVersion: "2024-06-20" });
const kripto = Stripe.createSubtleCryptoProvider();
const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
const GUN = 86400000;

Deno.serve(async (req) => {
  const imza = req.headers.get("stripe-signature");
  const govde = await req.text();
  let olay: Stripe.Event;
  try {
    olay = await stripe.webhooks.constructEventAsync(govde, imza ?? "", Deno.env.get("STRIPE_WEBHOOK_SECRET")!, undefined, kripto);
  } catch (_e) {
    return new Response("imza gecersiz", { status: 400 });
  }
  const o: any = olay.data.object;
  try {
    if (olay.type === "checkout.session.completed" && o.client_reference_id) {
      // Kesin süre fatura olayıyla gelir; o gelene kadar geçici süre ver (yıllık tutar ise 1 yıl).
      const yillik = (o.amount_total ?? 0) >= 5000; // 50 USD ve üstü (cent) = yıllık paket
      const { data: mevcut } = await sb.from("uyeler").select("premium_bitis").eq("user_id", o.client_reference_id).maybeSingle();
      const simdi = Date.now();
      const eski = mevcut?.premium_bitis ? new Date(mevcut.premium_bitis).getTime() : 0;
      const yeni = new Date(Math.max(eski, simdi + (yillik ? 366 : 32) * GUN)).toISOString();
      await sb.from("uyeler").update({ stripe_musteri: o.customer, abonelik_durum: "aktif", premium_bitis: yeni })
        .eq("user_id", o.client_reference_id);
    }
    if (olay.type === "invoice.paid" && o.customer) {
      const son = Math.max(0, ...(o.lines?.data ?? []).map((l: any) => l.period?.end ?? 0));
      if (son) {
        await sb.from("uyeler").update({ premium_bitis: new Date(son * 1000 + GUN).toISOString(), abonelik_durum: "aktif" })
          .eq("stripe_musteri", o.customer);
      }
    }
    if (olay.type === "customer.subscription.deleted" && o.customer) {
      await sb.from("uyeler").update({ abonelik_durum: "iptal" }).eq("stripe_musteri", o.customer);
    }
  } catch (e) {
    console.error(e);
    return new Response("islem hatasi", { status: 500 });
  }
  return new Response(JSON.stringify({ alindi: true }), { headers: { "Content-Type": "application/json" } });
});
