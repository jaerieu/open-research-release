import Physlib.Particles.StandardModel.AnomalyCancellation.Basic
import Physlib.Particles.StandardModel.AnomalyCancellation.NoGrav.Basic
import Physlib.Relativity.LorentzGroup.Boosts.Basic
import Physlib.Relativity.LorentzGroup.Boosts.Apply
import Physlib.Relativity.Tensors.RealTensor.Vector.MinkowskiProduct
import Physlib.Relativity.Tensors.RealTensor.Velocity.Basic
import QuantumInfo.States.Mixed.MState
import QuantumInfo.States.Pure.Qubit

-- Checks only public upstream types and lemmas. No private bridge is imported.
#check SMCharges
#check SM.SMNoGrav
#check LorentzGroup.γ_sq
#check Lorentz.Vector.boost_time_eq
#check Lorentz.Vector.minkowskiProductMap_symm
#check Lorentz.Velocity.mem_iff
#check MState
#check Qubit.Z
