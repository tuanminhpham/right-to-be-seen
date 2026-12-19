// SPDX-License-Identifier: MPL-2.0
import org.car2x.veins.base.modules.BaseWorldUtility;
import org.car2x.veins.base.modules.BaseMobility;
import org.car2x.veins.base.modules.IBaseApplLayer;
import org.car2x.veins.base.connectionManager.ConnectionManager;
import org.car2x.veins.nodes.Car;

simple TraceMotion extends BaseMobility {
    parameters:
        @class(TraceMotion);
        x = 0;
        y = 0;
        z = 0;
}

simple RtbsApp like IBaseApplLayer {
    parameters:
        int headerLength @unit(bit) = default(0bit);
    gates:
        input lowerLayerIn;
        output lowerLayerOut;
        input lowerControlIn;
        output lowerControlOut;
}

network Street {
    parameters:
        string folder;
        string scenario;
        string policy;
        string arm;
        string order;
        int nBg;
    submodules:
        world: BaseWorldUtility {
            parameters:
                playgroundSizeX = 500m;
                playgroundSizeY = 500m;
                playgroundSizeZ = 20m;
        }
        connectionManager: ConnectionManager {
            parameters:
                sendDirect = true;
                maxInterfDist = 800m;
        }
        node[3+nBg]: Car {
            parameters:
                applType = "RtbsApp";
                veinsmobilityType = "TraceMotion";
        }
    connections allowunconnected:
}
