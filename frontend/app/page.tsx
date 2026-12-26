import { Navbar } from "@/components/navbar";
import { HeroSection } from "@/components/landing/hero-section";
import { StatsSection } from "@/components/landing/stats-section";
import { WhyChooseSection } from "@/components/landing/why-choose-section";
import { FeaturesSection } from "@/components/landing/features-section";
import { CTASection } from "@/components/landing/cta-section";
import { Footer } from "@/components/landing/footer";

export default function Home() {
  return (
    <main className="min-h-screen">
      <Navbar />
      <HeroSection />
      <StatsSection />
      <WhyChooseSection />
      <FeaturesSection />
      <CTASection />
      <Footer />
    </main>
  );
}
