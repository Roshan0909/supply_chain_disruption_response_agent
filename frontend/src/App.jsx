import React, { useState, useEffect } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import Sidebar from './components/Sidebar';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Disruptions from './pages/Disruptions';
import KnowledgeBase from './pages/KnowledgeBase';
import WorkflowRunner from './pages/WorkflowRunner';
import ManualReview from './pages/ManualReview';
import AuditLogs from './pages/AuditLogs';
import SuppliersInventory from './pages/SuppliersInventory';
import Reports from './pages/Reports';

const demoCase1 = {
  id: 1,
  title: "Primary Tier-1 Supplier Fab Outage",
  disruption_type: "supplier_outage",
  affected_item_sku: "MCU-AUTOMOTIVE-X9",
  affected_supplier_name: "SiliconCraft Semiconductor Corp",
  severity: "CRITICAL",
  impact_description: "Taiwan fab fire halts 100% production of MCU-AUTOMOTIVE-X9. 0 units shipping for 21 days. Assembly lines starve in 4 days.",
  required_units: 1000,
  target_delivery_days: 7,
  max_approved_budget: 50000,
  status: "RECEIVED"
};

const ROLE_ALLOWED_TABS = {
  business_user: ['dashboard', 'disruptions', 'workflow', 'knowledge'],
  supply_chain_manager: ['dashboard', 'disruptions', 'workflow', 'manual-review', 'reports', 'entities', 'knowledge'],
  domain_expert: ['dashboard', 'knowledge', 'manual-review', 'entities'],
  compliance_reviewer: ['dashboard', 'audit', 'reports', 'knowledge'],
  admin: ['dashboard']
};

function MainApp() {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [selectedDisruption, setSelectedDisruption] = useState(null);
  const [selectedRun, setSelectedRun] = useState(null);

  // Enforce strict role isolation whenever role changes
  useEffect(() => {
    if (!user) return;
    const allowed = ROLE_ALLOWED_TABS[user.role] || ['dashboard'];
    if (!allowed.includes(activeTab)) {
      setActiveTab('dashboard');
    }
    if (!['business_user', 'supply_chain_manager'].includes(user.role)) {
      setSelectedDisruption(null);
      setSelectedRun(null);
    }
  }, [user?.role]);

  if (!user) {
    return <Login />;
  }

  const allowedTabs = ROLE_ALLOWED_TABS[user.role] || ['dashboard'];

  const handleSelectDisruption = (disruption, run = null) => {
    if (!allowedTabs.includes('workflow')) return;
    setSelectedDisruption(disruption);
    setSelectedRun(run);
    setActiveTab('workflow');
  };

  const handleLaunchDemoCase = () => {
    if (!allowedTabs.includes('workflow')) return;
    setSelectedDisruption(demoCase1);
    setSelectedRun(null);
    setActiveTab('workflow');
  };

  return (
    <div style={{ display: 'flex', minHeight: '100vh', background: '#f8fafc' }}>
      {/* Single Left Sidebar Navigation */}
      <Sidebar 
        activeTab={activeTab} 
        onTabChange={(tab) => {
          if (allowedTabs.includes(tab)) setActiveTab(tab);
        }} 
        selectedDisruption={selectedDisruption}
        onSelectWorkflow={() => {
          if (allowedTabs.includes('workflow')) setActiveTab('workflow');
        }}
        onLaunchDemo={handleLaunchDemoCase}
      />

      {/* Main Content Area strictly gated by role permissions */}
      <main style={{ flex: 1, minWidth: 0, height: '100vh', overflowY: 'auto' }}>
        {activeTab === 'dashboard' && (
          <Dashboard 
            onNavigate={(tab) => {
              if (allowedTabs.includes(tab)) setActiveTab(tab);
            }} 
            onLaunchDemo={handleLaunchDemoCase}
            onSelectDisruption={handleSelectDisruption}
          />
        )}
        {activeTab === 'disruptions' && allowedTabs.includes('disruptions') && (
          <Disruptions onSelectDisruption={handleSelectDisruption} />
        )}
        {activeTab === 'workflow' && allowedTabs.includes('workflow') && selectedDisruption && (
          <WorkflowRunner 
            disruption={selectedDisruption} 
            initialRun={selectedRun}
            onBack={() => setActiveTab('disruptions')} 
          />
        )}
        {activeTab === 'manual-review' && allowedTabs.includes('manual-review') && <ManualReview />}
        {activeTab === 'knowledge' && allowedTabs.includes('knowledge') && <KnowledgeBase />}
        {activeTab === 'entities' && allowedTabs.includes('entities') && <SuppliersInventory />}
        {activeTab === 'reports' && allowedTabs.includes('reports') && <Reports />}
        {activeTab === 'audit' && allowedTabs.includes('audit') && <AuditLogs />}
      </main>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <MainApp />
    </AuthProvider>
  );
}
