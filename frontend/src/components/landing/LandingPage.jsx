import SiteNavigation from '../SiteNavigation.jsx';
import HomeSection from './HomeSection.jsx';
import QuickActionsSection from './QuickActionsSection.jsx';
import LoansSection from './LoansSection.jsx';
import CalculatorSection from './CalculatorSection.jsx';
import ApplySection from './ApplySection.jsx';
import ImpactSection from './ImpactSection.jsx';
import ComplianceSection from './ComplianceSection.jsx';
import InvestorsSection from './InvestorsSection.jsx';
import FaqsSection from './FaqsSection.jsx';
import ContactSection from './ContactSection.jsx';
import SiteFooter from '../SiteFooter.jsx';
import { useEffect } from 'react';
import { landingInteractions } from '../../legacy/landingInteractions.js';

const sections = {
  loans: LoansSection,
  calculator: CalculatorSection,
  apply: ApplySection,
  impact: ImpactSection,
  compliance: ComplianceSection,
  investors: InvestorsSection,
  faqs: FaqsSection,
  contact: ContactSection,
};

export default function LandingPage({ page = 'home' }) {
  useEffect(() => {
    if ('IntersectionObserver' in window) return undefined;
    document.documentElement.classList.remove('reveal-motion-enabled');
    document.querySelectorAll('.reveal').forEach((element) => element.classList.add('in'));
    return undefined;
  }, []);

  useEffect(() => {
    const script = document.createElement('script');
    script.textContent = landingInteractions;
    document.body.appendChild(script);
    return () => script.remove();
  }, []);

  const Section = sections[page];
  return (
    <>
      <SiteNavigation page={Section ? page : 'home'} />
      {Section ? <Section /> : <><HomeSection /><LoansSection /><QuickActionsSection /></>}
      <SiteFooter />
    </>
  );
}
