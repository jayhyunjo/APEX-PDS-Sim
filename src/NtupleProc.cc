#include <CLHEP/Units/PhysicalConstants.h>
#include <CLHEP/Units/SystemOfUnits.h>

#include <NtupleProc.hh>
#include <RAT/DB.hh>
#include <RAT/DBLink.hh>
#include <RAT/DS/EV.hh>
#include <RAT/DS/MC.hh>
#include <RAT/DS/MCTrack.hh>
#include <RAT/DS/MCTrackStep.hh>
#include <cmath>
#include <limits>
#include <RAT/DS/Root.hh>
#include <RAT/DS/RunStore.hh>
#include <RAT/Log.hh>
#include <RAT/Processor.hh>
#include <RAT/Rat.hh>

namespace PTP {

NtupleProc::NtupleProc() : RAT::OutNtupleProc() {
  // The registered this->name is used by the macro when calling
  // /rat/proc ptpntuple
  this->name = "ptpntuple";
}

NtupleProc::~NtupleProc() { this->FillMeta(); }

void NtupleProc::AssignAdditionalAddresses() {
  // Compact per-track photon summary.  Written for every run, and in
  // particular usable with `include_tracking 0`, which suppresses the
  // step-by-step arrays: /tracking/storeTrajectory 1 is still needed so
  // that RAT keeps MCTracks in memory for us to summarise.
  this->outputTree->Branch("ptkID", &ptkID);
  this->outputTree->Branch("ptkParentID", &ptkParentID);
  this->outputTree->Branch("ptkWavelength0", &ptkWavelength0);
  this->outputTree->Branch("ptkLastProcess", &ptkLastProcess);
  this->outputTree->Branch("ptkLastVolume", &ptkLastVolume);
  this->outputTree->Branch("ptkLastX", &ptkLastX);
  this->outputTree->Branch("ptkLastY", &ptkLastY);
  this->outputTree->Branch("ptkLastZ", &ptkLastZ);
  this->outputTree->Branch("ptkSiPMEntryX", &ptkSiPMEntryX);
  this->outputTree->Branch("ptkNBoundary", &ptkNBoundary);
}

// Summarise every stored MC track into six scalars.  Process and volume
// names are interned into the same processCodeMap / volumeCodeMap the
// base class writes to the meta tree, so the codes decode identically
// whether or not full tracking was enabled.
void NtupleProc::FillTrackSummary(RAT::DS::Root* ds) {
  ptkID.clear();
  ptkParentID.clear();
  ptkWavelength0.clear();
  ptkLastProcess.clear();
  ptkLastVolume.clear();
  ptkLastX.clear();
  ptkLastY.clear();
  ptkLastZ.clear();
  ptkSiPMEntryX.clear();
  ptkNBoundary.clear();

  RAT::DS::MC* mc = ds->GetMC();
  if (!mc) return;
  const int nTracks = mc->GetMCTrackCount();
  for (int trk = 0; trk < nTracks; trk++) {
    RAT::DS::MCTrack* track = mc->GetMCTrack(trk);
    const int nSteps = track->GetMCTrackStepCount();
    if (nSteps < 1) continue;

    RAT::DS::MCTrackStep* first = track->GetMCTrackStep(0);
    RAT::DS::MCTrackStep* last = track->GetMCTrackStep(nSteps - 1);

    // Intern the final process / volume names.
    const std::string proc = last->GetProcess();
    if (processCodeMap.find(proc) == processCodeMap.end()) {
      processCodeMap[proc] = processCodeMap.size();
      processCodeIndex.push_back(processCodeMap.size() - 1);
      processName.push_back(proc);
    }
    const std::string vol = last->GetVolume();
    if (volumeCodeMap.find(vol) == volumeCodeMap.end()) {
      volumeCodeMap[vol] = volumeCodeMap.size();
      volumeCodeIndex.push_back(volumeCodeMap.size() - 1);
      volumeName.push_back(vol);
    }

    // Count boundary transports (TIR bounces plus volume entries/exits), and
    // record where the track first crossed into a SiPM package.  The volume
    // name prefix is fixed by the pmtarray factory (<array>_pmtenv_<n>).
    int nBoundary = 0;
    double sipmEntryX = std::numeric_limits<double>::quiet_NaN();
    for (int stp = 1; stp < nSteps; stp++) {
      RAT::DS::MCTrackStep *st = track->GetMCTrackStep(stp);
      if (st->GetProcess() == "Transportation") nBoundary++;
      if (std::isnan(sipmEntryX) && st->GetVolume().find("sipm") != std::string::npos) {
        // position of the step BEFORE entry, i.e. as the photon arrives
        sipmEntryX = track->GetMCTrackStep(stp - 1)->GetEndpoint().X();
      }
    }

    // Creation kinetic energy -> wavelength in nm.
    const double ke = first->GetKE();  // MeV
    const double wl = (ke > 0.0) ? (CLHEP::twopi * CLHEP::hbarc) / (ke * CLHEP::MeV) / CLHEP::nm : -1.0;

    ptkID.push_back(track->GetID());
    ptkParentID.push_back(track->GetParentID());
    ptkWavelength0.push_back(wl);
    ptkLastProcess.push_back(processCodeMap[proc]);
    ptkLastVolume.push_back(volumeCodeMap[vol]);
    const TVector3 endPos = last->GetEndpoint();
    ptkLastX.push_back(endPos.X());
    ptkLastY.push_back(endPos.Y());
    ptkLastZ.push_back(endPos.Z());
    ptkSiPMEntryX.push_back(sipmEntryX);
    ptkNBoundary.push_back(nBoundary);
  }
}

void NtupleProc::AssignAdditionalMetaAddresses() {
  // The base class writes the process/volume code maps only when
  // `include_tracking` is on, but the ptk* summary encodes its fates with
  // those same maps -- without them ptkLastProcess / ptkLastVolume cannot
  // be decoded.  Add them here when the base class has not.
  if (!this->metaTree->GetBranch("processCodeMap")) {
    this->metaTree->Branch("processCodeMap", &processCodeMap);
  }
  if (!this->metaTree->GetBranch("volumeCodeMap")) {
    this->metaTree->Branch("volumeCodeMap", &volumeCodeMap);
  }
  this->metaTree->Branch("geo_index", &geo_index);
  this->metaTree->Branch("geo_file", &geo_file);
  this->metaTree->Branch("experiment", &experiment);
  this->metaTree->Branch("source_pos_x", &source_pos_x);
  this->metaTree->Branch("source_pos_y", &source_pos_y);
  this->metaTree->Branch("source_pos_z", &source_pos_z);
  this->metaTree->Branch("source_rot_x", &source_rot_x);
  this->metaTree->Branch("source_rot_y", &source_rot_y);
  this->metaTree->Branch("source_rot_z", &source_rot_z);
}

void NtupleProc::FillEvent(RAT::DS::Root* ds, RAT::DS::EV* ev) { FillTrackSummary(ds); }

void NtupleProc::FillNoTriggerEvent(RAT::DS::Root* ds) { FillTrackSummary(ds); }

void NtupleProc::FillMeta() {
  RAT::DB* db = RAT::DB::Get();
  RAT::DBLinkPtr ldetector = db->GetLink("DETECTOR");
  try {
    experiment = ldetector->GetS("experiment");
  } catch (RAT::DBNotFoundError& e) {
    experiment = "";
    RAT::info << "Experiment not found." << newline;
  }

  try {
    geo_file = ldetector->GetS("geo_file");
  } catch (RAT::DBNotFoundError& e) {
    geo_file = "";
    RAT::info << "Geometry file not found." << newline;
  }

  try {
    geo_index = ldetector->GetD("geo_index");
  } catch (RAT::DBNotFoundError& e) {
    geo_index = -9999;
    RAT::info << "Geometry index not found." << newline;
  }

  // This only works if the cal source is named specifically
  try {
    RAT::DBLinkPtr lsource = db->GetLink("GEO", "source_mother");
    std::vector<double> source_pos = lsource->GetDArray("position");
    std::vector<double> source_rot = lsource->GetDArray("rotation");
    source_pos_x = source_pos[0];
    source_pos_y = source_pos[1];
    source_pos_z = source_pos[2];
    source_rot_x = source_rot[0];
    source_rot_y = source_rot[1];
    source_rot_z = source_rot[2];
  } catch (RAT::DBNotFoundError& e) {
    source_pos_x = -9999;
    source_pos_y = -9999;
    source_pos_z = -9999;
    source_rot_x = -9999;
    source_rot_y = -9999;
    source_rot_z = -9999;
    RAT::info << "Source location/rotation not identified." << newline;
  }
}

}  // namespace PTP
