#ifndef __PTP_NtupleProc__
#define __PTP_NtupleProc__

#include <Config.hh>
#include <RAT/DS/EV.hh>
#include <RAT/DS/Root.hh>
#include <RAT/OutNtupleProc.hh>
#include <RAT/Processor.hh>
#include <string>
#include <vector>

namespace PTP {

class NtupleProc : public RAT::OutNtupleProc {
 public:
  NtupleProc();
  ~NtupleProc();
  void AssignAdditionalAddresses() override;
  void AssignAdditionalMetaAddresses() override;
  void FillEvent(RAT::DS::Root*, RAT::DS::EV*) override;
  void FillNoTriggerEvent(RAT::DS::Root*) override;
  void FillMeta() override;

 protected:
  // Compact per-track photon summary (see DELTA_README.md, "Sankey
  // photon-flow diagrams").  Six scalars per optical-photon track give
  // the full lineage and fate without storing step-by-step
  // trajectories, which cost ~7 kB/photon.  Populated whenever RAT has
  // MC tracks in memory (/tracking/storeTrajectory 1), independently of
  // the base class's `include_tracking` option -- so a run can keep the
  // summary while writing no trajectories at all.
  void FillTrackSummary(RAT::DS::Root* ds);

  std::vector<int> ptkID;              // Geant4 track id
  std::vector<int> ptkParentID;        // parent track id (0 = primary)
  std::vector<double> ptkWavelength0;  // nm, at track creation
  std::vector<int> ptkLastProcess;     // code into processCodeMap
  std::vector<int> ptkLastVolume;      // code into volumeCodeMap
  std::vector<double> ptkLastX;        // mm, final step position -- lets the
  std::vector<double> ptkLastY;        // escape direction (backward / lateral /
  std::vector<double> ptkLastZ;        // behind the plate) be reconstructed
  std::vector<double> ptkSiPMEntryX;   // mm, x where the track first entered a
                                       // SiPM volume; NaN if it never did.
                                       // Separates arrivals on the 5.5 mm plate
                                       // edge from those on the package overhang.
  std::vector<int> ptkNBoundary;       // Transportation steps: boundary crossings
                                       // (TIR bounces + volume entries/exits).
                                       // Dominated by film-trapped 350 nm photons,
                                       // which bounce ~1400x in the 2 um pTP before
                                       // scattering (lambda_sc = 2.75 mm).

  double geo_index;
  std::string geo_file;
  std::string experiment;
  double source_pos_x;
  double source_pos_y;
  double source_pos_z;
  double source_rot_x;
  double source_rot_y;
  double source_rot_z;
};

}  // namespace PTP
#endif
