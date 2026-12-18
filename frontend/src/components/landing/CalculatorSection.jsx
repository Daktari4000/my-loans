import { useEffect, useRef } from 'react';
import HtmlMarkup from '../HtmlMarkup.jsx';
import { calculatorMarkup } from '../../markup/calculator.js';
import { getLoanPackages, getLoanQuote } from '../../services/api/pricing.js';

const money = (value) => 'KSh ' + Number(value).toLocaleString('en-KE', { maximumFractionDigits: 2 });

const calculatorWithStatus = calculatorMarkup
  .replace('<h3>Loan Calculator</h3>', '<h3>Loan Calculator</h3><p id="calcApiStatus" role="status">Loading package pricing…</p>')
  .replace('<span>500</span>', '<span>KSh 1K</span>')
  .replace('<span>3 mo</span>', '');

export default function CalculatorSection() {
  const container = useRef(null);
  useEffect(() => {
    const section = container.current;
    const find = (id) => section.querySelector('#' + id);
    const amount = find('calcAmt');
    const months = find('calcDays');
    if (!amount || !months) return undefined;
    amount.disabled = true;
    months.disabled = true;
    const controller = new AbortController();
    let quoteController;
    let packages = [];
    const write = (id, value) => { const element = find(id); if (element) element.textContent = value; };

    const setMessage = (message) => write('calcApiStatus', message);

    async function refreshQuote() {
      const selected = packages[Number(amount.value)];
      if (!selected) return;
      quoteController?.abort();
      quoteController = new AbortController();
      write('calcAmtLabel', money(selected.amount));
      write('calcDaysLabel', selected.months + ' months');
      for (const id of ['calcTotal', 'calcTotalSub', 'calcDaily', 'calcCost', 'calcPct', 'calcRate']) write(id, '—');
      setMessage('Loading quote…');
      try {
        const quote = await getLoanQuote(selected.amount, quoteController.signal);
        write('calcTotal', money(quote.total_repayment));
        write('calcTotalSub', 'Principal ' + money(quote.principal) + ' + Interest ' + money(quote.interest));
        write('calcDaily', money(Number(quote.total_repayment) / quote.months));
        write('calcCost', money(quote.interest));
        write('calcPct', (Number(quote.monthly_rate) * quote.months * 100).toFixed(1) + '%');
        write('calcRate', '1.6% / mo');
        const refund = quote.refund_preview;
        setMessage(refund
          ? 'Proposed full refund of a previously paid fee ' + money(refund.returned_fee)
            + ' · Net credit cost after refund ' + money(refund.net_cost_of_credit)
          : 'Withdrawal fee ' + money(quote.withdrawal_fee) + ' · Total including fee ' + money(quote.total_outlay));
      } catch (error) {
        if (error.name !== 'AbortError') setMessage('Pricing is unavailable. Please try again.');
      }
    }

    getLoanPackages(controller.signal).then((data) => {
      packages = data;
      if (!packages.length) { setMessage('No loan packages are available.'); return; }
      amount.disabled = false;
      amount.min = '0';
      amount.max = String(packages.length - 1);
      amount.step = '1';
      amount.value = String(Math.max(0, packages.findIndex((item) => item.amount === 20000)));
      months.min = '12';
      months.max = '12';
      months.value = '12';
      months.disabled = true;
      amount.addEventListener('input', refreshQuote);
      refreshQuote();
    }).catch((error) => {
      if (error.name !== 'AbortError') setMessage('Pricing is unavailable. Please try again.');
    });
    return () => {
      controller.abort();
      quoteController?.abort();
      amount.removeEventListener('input', refreshQuote);
    };
  }, []);
  return <div ref={container}><HtmlMarkup html={calculatorWithStatus} /></div>;
}
