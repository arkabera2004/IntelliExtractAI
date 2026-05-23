import React from 'react';
import { motion } from 'framer-motion';

interface PremiumLayoutProps {
  children: React.ReactNode;
  showHeader?: boolean;
  showFooter?: boolean;
}

export const PremiumLayout: React.FC<PremiumLayoutProps> = ({
  children,
  showHeader = true,
  showFooter = true,
}) => {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-slate-100">
      {/* Animated background orbs */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <motion.div
          className="absolute top-0 -left-40 w-80 h-80 bg-blue-200 rounded-full mix-blend-multiply filter blur-3xl opacity-20"
          animate={{
            y: [0, 40, 0],
          }}
          transition={{
            duration: 8,
            repeat: Infinity,
            ease: 'easeInOut',
          }}
        />
        <motion.div
          className="absolute top-0 -right-40 w-80 h-80 bg-purple-200 rounded-full mix-blend-multiply filter blur-3xl opacity-20"
          animate={{
            y: [0, -40, 0],
          }}
          transition={{
            duration: 10,
            repeat: Infinity,
            ease: 'easeInOut',
          }}
        />
        <motion.div
          className="absolute -bottom-8 left-1/2 w-80 h-80 bg-pink-200 rounded-full mix-blend-multiply filter blur-3xl opacity-20"
          animate={{
            x: [0, 40, 0],
          }}
          transition={{
            duration: 12,
            repeat: Infinity,
            ease: 'easeInOut',
          }}
        />
      </div>

      {/* Content */}
      <div className="relative z-10">
        {showHeader && <PremiumHeader />}

        <main className="flex-1">
          {children}
        </main>

        {showFooter && <PremiumFooter />}
      </div>
    </div>
  );
};

const PremiumHeader: React.FC = () => {
  return (
    <motion.header
      className="sticky top-0 z-50 backdrop-blur-md bg-white/80 border-b border-slate-200/50"
      initial={{ y: -100 }}
      animate={{ y: 0 }}
      transition={{ duration: 0.5 }}
    >
      <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
        <motion.div
          className="flex items-center gap-2"
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
        >
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-600 to-blue-700 flex items-center justify-center">
            <span className="text-white font-bold text-sm">AI</span>
          </div>
          <span className="font-semibold text-slate-900">IntelliExtract</span>
        </motion.div>

        <nav className="hidden md:flex items-center gap-8">
          <a href="#" className="text-sm text-slate-600 hover:text-slate-900 transition-colors">
            Docs
          </a>
          <a href="#" className="text-sm text-slate-600 hover:text-slate-900 transition-colors">
            Pricing
          </a>
          <motion.a
            href="#"
            className="px-4 py-2 rounded-lg text-sm font-medium bg-blue-600 text-white hover:bg-blue-700 transition-colors"
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
          >
            Get Started
          </motion.a>
        </nav>
      </div>
    </motion.header>
  );
};

const PremiumFooter: React.FC = () => {
  return (
    <footer className="mt-24 border-t border-slate-200/50 bg-white/50 backdrop-blur-sm">
      <div className="max-w-7xl mx-auto px-6 py-12">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-8 mb-8">
          <div>
            <h3 className="font-semibold text-slate-900 mb-4">Product</h3>
            <ul className="space-y-2 text-sm text-slate-600">
              <li><a href="#" className="hover:text-slate-900 transition">Features</a></li>
              <li><a href="#" className="hover:text-slate-900 transition">Pricing</a></li>
              <li><a href="#" className="hover:text-slate-900 transition">Security</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold text-slate-900 mb-4">Developers</h3>
            <ul className="space-y-2 text-sm text-slate-600">
              <li><a href="#" className="hover:text-slate-900 transition">API Docs</a></li>
              <li><a href="#" className="hover:text-slate-900 transition">SDK</a></li>
              <li><a href="#" className="hover:text-slate-900 transition">Examples</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold text-slate-900 mb-4">Company</h3>
            <ul className="space-y-2 text-sm text-slate-600">
              <li><a href="#" className="hover:text-slate-900 transition">About</a></li>
              <li><a href="#" className="hover:text-slate-900 transition">Blog</a></li>
              <li><a href="#" className="hover:text-slate-900 transition">Contact</a></li>
            </ul>
          </div>
          <div>
            <h3 className="font-semibold text-slate-900 mb-4">Legal</h3>
            <ul className="space-y-2 text-sm text-slate-600">
              <li><a href="#" className="hover:text-slate-900 transition">Privacy</a></li>
              <li><a href="#" className="hover:text-slate-900 transition">Terms</a></li>
              <li><a href="#" className="hover:text-slate-900 transition">Status</a></li>
            </ul>
          </div>
        </div>

        <div className="pt-8 border-t border-slate-200 flex flex-col md:flex-row items-center justify-between">
          <p className="text-sm text-slate-600">
            © 2024 IntelliExtract AI. All rights reserved.
          </p>
          <div className="flex items-center gap-4 mt-4 md:mt-0">
            <a href="#" className="text-slate-600 hover:text-slate-900 transition">Twitter</a>
            <a href="#" className="text-slate-600 hover:text-slate-900 transition">GitHub</a>
            <a href="#" className="text-slate-600 hover:text-slate-900 transition">LinkedIn</a>
          </div>
        </div>
      </div>
    </footer>
  );
};

export default PremiumLayout;
